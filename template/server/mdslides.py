"""
mdslides.py - a tiny, dependency-free Markdown -> HTML slide renderer.

Supported (deliberately small so lesson authors can learn it in 5 minutes):

  * Front matter at the top of a file:      ---\n title: X\n order: 10\n ---
  * Slide separator: a line containing only  ---
  * # / ## / ### headings, paragraphs, **bold**, *italic*, `code`,
    [links](url), ![images](assets/pic.png)
  * - bullet and 1. numbered lists (nest with 2+ spaces)
  * | tables | with | a --- separator row |
  * > quotes and GitHub-style callouts:  > [!TIP]  > [!NOTE]  > [!WARNING]
  * fenced code blocks with an info string:
        ```bash            plain block with a Copy button
        ```bash run        adds a "Run" button (executes in the practice terminal)
        ```bash file=x.sh  adds a "Save" button (writes x.sh into the work dir)
  * raw HTML blocks (a block whose first line starts with "<") pass through,
    which is how widgets are embedded:  <div data-widget="ssh-keys"></div>
  * {{ variable }} substitution from lessons.conf [variables] + session info

Python 3.6+ compatible, stdlib only.
"""

import html
import re

_VAR_RE = re.compile(r"\{\{\s*([A-Za-z0-9_.-]+)\s*\}\}")


def substitute(text, variables):
    """Replace {{ name }} with variables[name]; unknown names are left alone."""
    def rep(m):
        key = m.group(1)
        if key in variables:
            return str(variables[key])
        return m.group(0)
    return _VAR_RE.sub(rep, text)


def parse_front_matter(text):
    """Return (meta_dict, body). Front matter must start on line 1."""
    meta = {}
    lines = text.splitlines()
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                for raw in lines[1:i]:
                    if ":" in raw and not raw.lstrip().startswith("#"):
                        k, v = raw.split(":", 1)
                        meta[k.strip().lower()] = v.strip().strip('"').strip("'")
                return meta, "\n".join(lines[i + 1:])
    return meta, text


def split_slides(body):
    """Split on lines that are exactly '---', ignoring fenced code."""
    slides, cur, in_fence = [], [], False
    for line in body.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        if not in_fence and line.strip() == "---":
            slides.append("\n".join(cur))
            cur = []
        else:
            cur.append(line)
    slides.append("\n".join(cur))
    return [s for s in slides if s.strip()]


# ---------------------------------------------------------------- inline

_CODE_SPAN = re.compile(r"`([^`]+)`")
_IMG = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)\)")
_LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
_BOLD = re.compile(r"\*\*(.+?)\*\*")
_ITAL = re.compile(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])")
_KBD = re.compile(r"\[\[([^\]]+)\]\]")


def _safe_url(url):
    u = url.strip()
    if re.match(r"^(javascript|data|vbscript):", u, re.I):
        return "#"
    return u


def inline(text):
    codes = []

    def stash(m):
        codes.append("<code>%s</code>" % html.escape(m.group(1), quote=False))
        return "\x00%d\x00" % (len(codes) - 1)

    text = _CODE_SPAN.sub(stash, text)
    text = html.escape(text, quote=False)
    text = _IMG.sub(lambda m: '<img alt="%s" src="%s">' % (
        html.escape(m.group(1)), html.escape(_safe_url(m.group(2)))), text)

    def link(m):
        url = _safe_url(m.group(2))
        ext = url.startswith("http")
        return '<a href="%s"%s>%s</a>' % (
            html.escape(url), ' target="_blank" rel="noopener"' if ext else "", m.group(1))

    text = _LINK.sub(link, text)
    text = _BOLD.sub(r"<strong>\1</strong>", text)
    text = _ITAL.sub(r"<em>\1</em>", text)
    text = _KBD.sub(r"<kbd>\1</kbd>", text)
    return re.sub("\x00(\\d+)\x00", lambda m: codes[int(m.group(1))], text)


# ---------------------------------------------------------------- code

def highlight_shell(code):
    """Very light highlighting: comments and #SBATCH directives."""
    out = []
    for line in code.split("\n"):
        esc = html.escape(line, quote=False)
        s = line.lstrip()
        if s.startswith("#SBATCH"):
            out.append('<span class="hl-dir">%s</span>' % esc)
        elif s.startswith("#!"):
            out.append('<span class="hl-shebang">%s</span>' % esc)
        elif s.startswith("#"):
            out.append('<span class="hl-com">%s</span>' % esc)
        elif s.startswith("$ "):
            out.append('<span class="hl-prompt">$ </span>%s' % html.escape(s[2:], quote=False))
        else:
            out.append(esc)
    return "\n".join(out)


def parse_info(info):
    """'bash run'  'bash file=hello.sbatch'  ->  (lang, kind, filename)"""
    parts = info.split()
    lang = parts[0] if parts else ""
    kind, fname = "copy", ""
    for p in parts[1:]:
        if p == "run":
            kind = "run"
        elif p.startswith("file="):
            kind, fname = "file", p[5:]
    return lang, kind, fname


# ---------------------------------------------------------------- blocks

class Renderer(object):
    """Render one lesson. Collects runnable / saveable blocks so the server
    can look them up by id instead of trusting text sent by the browser."""

    def __init__(self, lesson_id):
        self.lesson_id = lesson_id
        self.blocks = {}      # block_id -> {"kind","lang","code","file"}
        self._n = 0

    def render_slide(self, md):
        return self._blocks(md.split("\n"))

    def _blocks(self, lines):
        out, i, n = [], 0, len(lines)
        while i < n:
            line = lines[i]
            s = line.strip()
            if not s:
                i += 1
                continue

            # fenced code
            if s.startswith("```"):
                info = s[3:].strip()
                j, buf = i + 1, []
                while j < n and not lines[j].strip().startswith("```"):
                    buf.append(lines[j])
                    j += 1
                out.append(self._code(info, "\n".join(buf)))
                i = j + 1
                continue

            # heading
            m = re.match(r"^(#{1,4})\s+(.*)$", s)
            if m:
                lvl = len(m.group(1))
                out.append("<h%d>%s</h%d>" % (lvl, inline(m.group(2)), lvl))
                i += 1
                continue

            # raw html block
            if s.startswith("<"):
                buf = []
                while i < n and lines[i].strip():
                    buf.append(lines[i])
                    i += 1
                out.append("\n".join(buf))
                continue

            # blockquote / callout
            if s.startswith(">"):
                buf = []
                while i < n and lines[i].strip().startswith(">"):
                    buf.append(re.sub(r"^\s*>\s?", "", lines[i]))
                    i += 1
                out.append(self._quote(buf))
                continue

            # table
            if s.startswith("|") and i + 1 < n and re.match(r"^\s*\|?\s*:?-{2,}", lines[i + 1]):
                buf = []
                while i < n and lines[i].strip().startswith("|"):
                    buf.append(lines[i])
                    i += 1
                out.append(self._table(buf))
                continue

            # list
            if re.match(r"^\s*([-*+]|\d+[.)])\s+", line):
                buf = []
                while i < n and (lines[i].strip() == "" or
                                 re.match(r"^\s*([-*+]|\d+[.)])\s+", lines[i]) or
                                 lines[i].startswith("  ")):
                    if lines[i].strip() == "":
                        # a blank line ends the list unless more list follows
                        if i + 1 < n and (re.match(r"^\s*([-*+]|\d+[.)])\s+", lines[i + 1])
                                          or lines[i + 1].startswith("  ")):
                            i += 1
                            continue
                        break
                    buf.append(lines[i])
                    i += 1
                out.append(self._list(buf))
                continue

            # paragraph
            buf = []
            while i < n and lines[i].strip() and not self._starts_block(lines[i]):
                buf.append(lines[i].strip())
                i += 1
            if not buf:      # defensive: never loop forever
                buf.append(lines[i].strip())
                i += 1
            out.append("<p>%s</p>" % inline(" ".join(buf)))
        return "\n".join(out)

    @staticmethod
    def _starts_block(line):
        s = line.strip()
        return (s.startswith("```") or s.startswith(">") or s.startswith("|")
                or re.match(r"^#{1,4}\s", s) is not None
                or re.match(r"^\s*([-*+]|\d+[.)])\s+", line) is not None)

    def _code(self, info, code):
        lang, kind, fname = parse_info(info)
        self._n += 1
        bid = "%s:%d" % (self.lesson_id, self._n)
        self.blocks[bid] = {"kind": kind, "lang": lang, "code": code, "file": fname}
        body = highlight_shell(code) if lang in ("bash", "sh", "shell", "console", "") \
            else html.escape(code, quote=False)
        attrs = 'data-block="%s" data-kind="%s"' % (html.escape(bid), kind)
        if fname:
            attrs += ' data-file="%s"' % html.escape(fname)
        label = html.escape(fname or lang or "text")
        return ('<div class="code" %s><div class="code-bar"><span class="code-label">%s</span>'
                '<span class="code-actions"></span></div><pre><code>%s</code></pre></div>'
                % (attrs, label, body))

    def _quote(self, lines):
        kind = None
        if lines:
            m = re.match(r"^\s*\[!(NOTE|TIP|WARNING|IMPORTANT|CAUTION|TRY)\]\s*(.*)$", lines[0], re.I)
            if m:
                kind = m.group(1).lower()
                rest = m.group(2)
                lines = ([rest] if rest else []) + lines[1:]
        inner = self._blocks(lines)
        if kind:
            titles = {"note": "Note", "tip": "Tip", "warning": "Warning",
                      "important": "Important", "caution": "Caution", "try": "Try it"}
            return ('<div class="callout callout-%s"><div class="callout-title">%s</div>%s</div>'
                    % (kind, titles[kind], inner))
        return "<blockquote>%s</blockquote>" % inner

    def _table(self, lines):
        def cells(l):
            l = l.strip()
            if l.startswith("|"):
                l = l[1:]
            if l.endswith("|"):
                l = l[:-1]
            return [c.strip() for c in l.split("|")]
        head = cells(lines[0])
        rows = [cells(l) for l in lines[2:]]
        h = "".join("<th>%s</th>" % inline(c) for c in head)
        b = "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c) for c in r) for r in rows)
        return "<table><thead><tr>%s</tr></thead><tbody>%s</tbody></table>" % (h, b)

    def _list(self, lines):
        base = len(lines[0]) - len(lines[0].lstrip())
        ordered = re.match(r"^\s*\d+[.)]\s+", lines[0]) is not None
        items, cur = [], None
        for l in lines:
            ind = len(l) - len(l.lstrip())
            m = re.match(r"^\s*([-*+]|\d+[.)])\s+(.*)$", l)
            if m and ind <= base + 1:
                cur = [m.group(2)]
                items.append(cur)
            elif cur is not None:
                cur.append(l)
        out = []
        for it in items:
            first, rest = it[0], it[1:]
            sub = ""
            if rest:
                dedent = min(len(r) - len(r.lstrip()) for r in rest if r.strip())
                sub = self._blocks([r[dedent:] for r in rest])
            out.append("<li>%s%s</li>" % (inline(first), sub))
        tag = "ol" if ordered else "ul"
        return "<%s>%s</%s>" % (tag, "".join(out), tag)


def render_lesson(lesson_id, text, variables):
    """Return (meta, [slide_html, ...], blocks)."""
    meta, body = parse_front_matter(text)
    body = substitute(body, variables)
    r = Renderer(lesson_id)
    slides = [r.render_slide(s) for s in split_slides(body)]
    return meta, slides, r.blocks
