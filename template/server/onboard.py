#!/usr/bin/env python3
"""
onboard.py - Slurm onboarding web app for Open OnDemand.

Runs inside the user's Slurm job (as the user), behind OOD's /rnode/ proxy.
Stdlib only, Python 3.6+.

Lessons are Markdown files in one or more lesson directories. Later
directories override earlier ones with the same file name, so a site can
keep its own lessons in /etc/ood/config/apps/<app>/lessons and survive
app upgrades. lessons.conf files are merged in the same order.

Usage:
    ONBOARD_TOKEN=secret python3 onboard.py --port 8080 \
        --lessons template/lessons [--lessons /site/lessons] \
        [--conf template/lessons/lessons.conf] [--conf /site/lessons.conf]
"""

import argparse
import base64
import binascii
import configparser
import getpass
import hashlib
import hmac
import json
import mimetypes
import os
import re
import shutil
import signal
import socket
import socketserver
import struct
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mdslides  # noqa: E402

STATIC_DIR = os.path.join(HERE, "static")

DEFAULT_FEATURES = {
    "terminal": True,       # free-form practice terminal
    "run_buttons": True,    # "Run" buttons on ```bash run blocks
    "save_files": True,     # "Save" buttons on ```bash file=... blocks
    "key_install": True,    # SSH key widget may append to ~/.ssh/authorized_keys
    "shell_link": True,     # link to OOD's Shell app on this node
}

# Commands that need a real TTY; the practice terminal has none.
INTERACTIVE_RE = re.compile(
    r"(^|[;&|]\s*)(srun\b[^;&|]*--pty|salloc\b|vim?\b|nano\b|emacs\b|top\b|htop\b|"
    r"less\b|more\b|man\b|ssh\b(?![-\w])(?!-keygen)|watch\b|tmux\b|screen\b|python3?\s*$|bash\s*$)")

PUBKEY_RE = re.compile(
    r"^(ssh-ed25519|ssh-rsa|ecdsa-sha2-nistp(256|384|521)|"
    r"sk-ssh-ed25519@openssh\.com|sk-ecdsa-sha2-nistp256@openssh\.com)\s+[A-Za-z0-9+/=]+(\s+.*)?$")


def truthy(v):
    return str(v).strip().lower() in ("1", "on", "yes", "true", "enabled", "show")


# ======================================================================
# Configuration and lessons
# ======================================================================

class Library(object):
    """Loads config + lessons from disk on every call, so authors can edit
    a lesson and just press reload in the browser."""

    def __init__(self, lesson_dirs, conf_files, session_vars):
        self.lesson_dirs = [d for d in lesson_dirs if d and os.path.isdir(d)]
        self.conf_files = conf_files
        self.session_vars = session_vars

    def config(self):
        cp = configparser.ConfigParser(interpolation=None)
        cp.optionxform = str  # keep lesson ids' case
        for f in self.conf_files:
            if f and os.path.isfile(f):
                cp.read(f)
        lessons = dict(cp.items("lessons")) if cp.has_section("lessons") else {}
        feats = dict(DEFAULT_FEATURES)
        if cp.has_section("features"):
            for k, v in cp.items("features"):
                feats[k] = truthy(v)
        variables = dict(cp.items("variables")) if cp.has_section("variables") else {}
        variables.update(self.session_vars)
        settings = dict(cp.items("settings")) if cp.has_section("settings") else {}
        return {"lessons": lessons, "features": feats,
                "variables": variables, "settings": settings}

    def files(self):
        """lesson_id -> path; later dirs override earlier ones."""
        found = {}
        for d in self.lesson_dirs:
            for name in sorted(os.listdir(d)):
                if name.endswith(".md") and not name.startswith((".", "_")) \
                        and name.lower() != "readme.md":
                    found[name[:-3]] = os.path.join(d, name)
        return found

    def load(self, include_disabled=False):
        cfg = self.config()
        out = []
        for lid, path in self.files().items():
            try:
                with open(path, encoding="utf-8") as fh:
                    text = fh.read()
            except (IOError, OSError, UnicodeDecodeError) as e:
                sys.stderr.write("could not read %s: %s\n" % (path, e))
                continue
            meta, slides, blocks = mdslides.render_lesson(lid, text, cfg["variables"])
            # Admin switch in lessons.conf wins over the lesson's own front matter.
            if lid in cfg["lessons"]:
                enabled = truthy(cfg["lessons"][lid])
            else:
                enabled = truthy(meta.get("enabled", "true"))
            if not enabled and not include_disabled:
                continue
            try:
                order = float(meta.get("order", "1000"))
            except ValueError:
                order = 1000.0
            out.append({
                "id": lid,
                "title": meta.get("title", lid),
                "section": meta.get("section", ""),
                "summary": meta.get("summary", ""),
                "minutes": meta.get("minutes", ""),
                "order": order,
                "enabled": enabled,
                "slides": slides,
                "blocks": blocks,
                "source": path,
            })
        out.sort(key=lambda l: (l["order"], l["id"]))
        return cfg, out

    def asset_path(self, rel):
        """Resolve lessons/assets/... safely; later dirs win."""
        rel = rel.lstrip("/")
        for d in reversed(self.lesson_dirs):
            p = os.path.realpath(os.path.join(d, rel))
            if p.startswith(os.path.realpath(d) + os.sep) and os.path.isfile(p):
                return p
        return None


# ======================================================================
# Practice shell
# ======================================================================

class Shell(object):
    """Runs one command at a time with `bash -l`, keeping the working
    directory between commands. No TTY: interactive programs are refused."""

    def __init__(self, start_dir, timeout):
        self.cwd = start_dir
        self.timeout = timeout
        self.lock = threading.Lock()

    def run(self, cmd):
        cmd = cmd.strip()
        if not cmd:
            return {"output": "", "rc": 0, "cwd": self.cwd}
        if INTERACTIVE_RE.search(cmd):
            return {"output": ("This practice terminal has no TTY, so interactive programs "
                               "(editors, pagers, srun --pty, salloc, ssh...) won't work here.\n"
                               "Use the 'Open full terminal' button for those."),
                    "rc": 1, "cwd": self.cwd, "refused": True}
        with self.lock:
            fd, pwdfile = tempfile.mkstemp(prefix="onboard-pwd-")
            os.close(fd)
            script = ('cd -- "$ONBOARD_CWD" 2>/dev/null || cd ~\n'
                      'trap \'pwd > "$ONBOARD_PWDFILE"\' EXIT\n'
                      + cmd + "\n")
            env = dict(os.environ)
            env.update({"ONBOARD_CWD": self.cwd, "ONBOARD_PWDFILE": pwdfile,
                        "TERM": "dumb", "PAGER": "cat", "GIT_PAGER": "cat",
                        "SYSTEMD_PAGER": "", "COLUMNS": "120", "LMOD_PAGER": "none"})
            env.pop("ONBOARD_TOKEN", None)
            t0 = time.time()
            try:
                p = subprocess.Popen(["bash", "-l", "-c", script], stdin=subprocess.DEVNULL,
                                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                     env=env, start_new_session=True)
                try:
                    out, _ = p.communicate(timeout=self.timeout)
                    timed_out = False
                except subprocess.TimeoutExpired:
                    try:
                        os.killpg(p.pid, signal.SIGKILL)
                    except OSError:
                        pass
                    out, _ = p.communicate()
                    timed_out = True
                text = out.decode("utf-8", "replace")
                if len(text) > 200000:
                    text = text[:200000] + "\n... (output truncated)"
                if timed_out:
                    text += "\n[stopped after %ds - long-running work belongs in sbatch!]" % self.timeout
                try:
                    with open(pwdfile) as fh:
                        newcwd = fh.read().strip()
                    if newcwd and os.path.isdir(newcwd):
                        self.cwd = newcwd
                except (IOError, OSError):
                    pass
                return {"output": text, "rc": p.returncode, "cwd": self.cwd,
                        "seconds": round(time.time() - t0, 2)}
            finally:
                try:
                    os.unlink(pwdfile)
                except OSError:
                    pass


# ======================================================================
# SSH key helper
# ======================================================================

def ssh_status():
    home = os.path.expanduser("~")
    sshdir = os.path.join(home, ".ssh")
    ak = os.path.join(sshdir, "authorized_keys")
    checks, keys = [], []

    def mode(p):
        return oct(os.stat(p).st_mode & 0o777)[2:] if os.path.exists(p) else None

    hm = os.stat(home).st_mode
    checks.append({"what": "Home directory not writable by group/others",
                   "ok": not (hm & 0o022), "detail": "mode %s" % oct(hm & 0o777)[2:],
                   "fix": "chmod go-w ~"})
    sm = mode(sshdir)
    checks.append({"what": "~/.ssh exists with mode 700", "ok": sm == "700",
                   "detail": "mode %s" % sm if sm else "missing",
                   "fix": "mkdir -p ~/.ssh && chmod 700 ~/.ssh"})
    am = mode(ak)
    checks.append({"what": "~/.ssh/authorized_keys mode 600 (or 644)",
                   "ok": am in ("600", "644", "400"),
                   "detail": "mode %s" % am if am else "missing",
                   "fix": "touch ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys"})
    if os.path.isfile(ak):
        with open(ak, encoding="utf-8", errors="replace") as fh:
            for n, line in enumerate(fh, 1):
                s = line.strip()
                if not s or s.startswith("#"):
                    continue
                keys.append({"line": n, "fingerprint": fingerprint(s) or "(unparseable line)",
                             "comment": s.split()[-1] if len(s.split()) >= 3 else ""})
    for name in ("id_ed25519", "id_rsa", "id_ecdsa"):
        p = os.path.join(sshdir, name)
        if os.path.isfile(p):
            m = mode(p)
            checks.append({"what": "Private key ~/.ssh/%s readable only by you" % name,
                           "ok": m in ("600", "400"), "detail": "mode %s" % m,
                           "fix": "chmod 600 ~/.ssh/%s" % name})
    return {"checks": checks, "keys": keys}


KEY_TYPES = ("ssh-ed25519", "ssh-rsa", "ecdsa-sha2-nistp256", "ecdsa-sha2-nistp384",
             "ecdsa-sha2-nistp521", "sk-ssh-ed25519@openssh.com",
             "sk-ecdsa-sha2-nistp256@openssh.com")


def parse_pubkey(line):
    """Parse an OpenSSH public key (optionally with authorized_keys options in
    front). Returns (type, blob_b64, comment) or None. Pure Python: checks the
    base64 blob really encodes a key of the stated type."""
    parts = line.strip().split()
    for i, p in enumerate(parts):
        if p in KEY_TYPES and i + 1 < len(parts):
            ktype, b64 = p, parts[i + 1]
            try:
                blob = base64.b64decode(b64.encode("ascii"), validate=True)
                (n,) = struct.unpack(">I", blob[:4])
                if blob[4:4 + n].decode("ascii") != ktype or len(blob) < 4 + n + 16:
                    return None
            except (ValueError, struct.error, UnicodeError, binascii.Error):
                return None
            return ktype, b64, " ".join(parts[i + 2:])
    return None


def fingerprint(line):
    """SHA256 fingerprint in the same format as `ssh-keygen -l`."""
    k = parse_pubkey(line)
    if not k:
        return None
    digest = hashlib.sha256(base64.b64decode(k[1])).digest()
    fp = base64.b64encode(digest).decode().rstrip("=")
    return "SHA256:%s %s (%s)" % (fp, k[2] or "no comment", k[0])


def add_key(key):
    key = (key or "").strip()
    if "PRIVATE KEY" in key:
        return 400, {"error": "That is a PRIVATE key. Never paste or share it. "
                              "Paste the contents of the .pub file instead."}
    if "\n" in key or "\r" in key:
        return 400, {"error": "Paste exactly one public key (a single line)."}
    if not PUBKEY_RE.match(key):
        return 400, {"error": "That doesn't look like an OpenSSH public key "
                              "(it should start with ssh-ed25519, ssh-rsa or ecdsa-...)."}
    fp = fingerprint(key)
    if not fp:
        return 400, {"error": "That key is damaged or incomplete. Copy the whole line "
                              "from the .pub file and try again."}
    sshdir = os.path.expanduser("~/.ssh")
    ak = os.path.join(sshdir, "authorized_keys")
    os.makedirs(sshdir, exist_ok=True)
    os.chmod(sshdir, 0o700)
    body = key.split()[1]
    if os.path.isfile(ak):
        with open(ak, encoding="utf-8", errors="replace") as fh:
            existing = fh.read()
        if body in existing:
            return 200, {"ok": True, "message": "That key is already installed.",
                         "fingerprint": fp}
        backup = ak + ".bak-onboarding-" + time.strftime("%Y%m%d-%H%M%S")
        shutil.copy2(ak, backup)
        needs_nl = existing and not existing.endswith("\n")
    else:
        backup, needs_nl = None, False
    with open(ak, "a", encoding="utf-8") as fh:
        fh.write(("\n" if needs_nl else "") + key + "\n")
    os.chmod(ak, 0o600)
    msg = "Key added to ~/.ssh/authorized_keys."
    if backup:
        msg += " Previous file backed up to %s." % backup.replace(os.path.expanduser("~"), "~")
    return 200, {"ok": True, "message": msg, "fingerprint": fp}


# ======================================================================
# HTTP
# ======================================================================

class App(object):
    def __init__(self, args):
        self.token = os.environ.get("ONBOARD_TOKEN", "")
        if not self.token:
            sys.exit("ONBOARD_TOKEN must be set")
        self.port = args.port
        self.host = socket.gethostname()
        self.user = getpass.getuser()
        self.workdir = os.path.expanduser(args.workdir)
        session_vars = {
            "user": self.user,
            "host": self.host,
            "short_host": self.host.split(".")[0],
            "cluster": os.environ.get("ONBOARD_CLUSTER", ""),
            "job_id": os.environ.get("SLURM_JOB_ID", "(not in a job)"),
            "partition": os.environ.get("SLURM_JOB_PARTITION", ""),
            "workdir": args.workdir,
        }
        self.library = Library(args.lessons, args.conf, session_vars)
        self.shell = Shell(os.path.expanduser("~"), args.timeout)
        self.cookie = "onboard_%d" % args.port


def make_handler(app):
    class Handler(BaseHTTPRequestHandler):
        server_version = "SlurmOnboarding/1.0"

        def log_message(self, fmt, *a):
            sys.stderr.write("%s - %s\n" % (time.strftime("%H:%M:%S"), fmt % a))

        # ---------- helpers
        def authed(self):
            for part in self.headers.get("Cookie", "").split(";"):
                k, _, v = part.strip().partition("=")
                if k == app.cookie and hmac.compare_digest(v, app.token):
                    return True
            return False

        def csrf_ok(self):
            return hmac.compare_digest(self.headers.get("X-Onboard-Token", ""), app.token)

        def send(self, code, body, ctype="text/html; charset=utf-8", extra=None):
            if isinstance(body, str):
                body = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def json(self, code, obj):
            self.send(code, json.dumps(obj), "application/json")

        def body_json(self):
            n = int(self.headers.get("Content-Length") or 0)
            if n > 1000000:
                return None
            try:
                return json.loads(self.rfile.read(n).decode("utf-8") or "{}")
            except ValueError:
                return None

        def file(self, path):
            ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
            if ctype.startswith("text/") or ctype in ("application/javascript",):
                ctype += "; charset=utf-8"
            with open(path, "rb") as fh:
                self.send(200, fh.read(), ctype)

        # ---------- GET
        def do_GET(self):
            url = urlparse(self.path)
            path, q = url.path, parse_qs(url.query)

            if path == "/login":
                tok = (q.get("token") or [""])[0]
                if hmac.compare_digest(tok, app.token):
                    # No Path attribute: the browser scopes the cookie to
                    # /rnode/<host>/<port>/ automatically.
                    return self.send(302, "", extra={
                        "Location": "./",
                        "Set-Cookie": "%s=%s; HttpOnly; SameSite=Lax" % (app.cookie, app.token)})
                return self.send(403, DENIED)

            if path.startswith("/static/"):
                p = os.path.realpath(os.path.join(STATIC_DIR, path[len("/static/"):]))
                if p.startswith(os.path.realpath(STATIC_DIR) + os.sep) and os.path.isfile(p):
                    return self.file(p)
                return self.send(404, "not found", "text/plain")

            if not self.authed():
                return self.send(403, DENIED)

            if path in ("/", "/index.html"):
                with open(os.path.join(STATIC_DIR, "index.html"), encoding="utf-8") as fh:
                    page = fh.read().replace("__ONBOARD_TOKEN__", app.token)
                return self.send(200, page)

            if path.startswith("/assets/"):
                p = app.library.asset_path(path)
                return self.file(p) if p else self.send(404, "not found", "text/plain")

            if path == "/api/lessons":
                cfg, lessons = app.library.load()
                feats = cfg["features"]
                v = cfg["variables"]
                return self.json(200, {
                    "site": {
                        "name": v.get("site_name", "the cluster"),
                        "tagline": v.get("tagline", ""),
                        "support": v.get("support_contact", ""),
                        "docs_url": v.get("docs_url", ""),
                    },
                    "session": {"user": app.user, "host": app.host,
                                "job_id": v.get("job_id"), "cluster": v.get("cluster"),
                                "workdir": v.get("workdir")},
                    "features": feats,
                    "shell_url": ("/pun/sys/shell/ssh/%s" % app.host) if feats.get("shell_link") else "",
                    "lessons": [{"id": l["id"], "title": l["title"], "section": l["section"],
                                 "summary": l["summary"], "minutes": l["minutes"],
                                 "slides": l["slides"]} for l in lessons],
                })

            if path == "/api/ssh/status":
                return self.json(200, ssh_status())

            return self.send(404, "not found", "text/plain")

        # ---------- POST
        def do_POST(self):
            if not (self.authed() and self.csrf_ok()):
                return self.json(403, {"error": "not authorized"})
            path = urlparse(self.path).path
            data = self.body_json()
            if data is None:
                return self.json(400, {"error": "bad request"})
            cfg, lessons = app.library.load()
            feats = cfg["features"]
            blocks = {}
            for l in lessons:
                blocks.update(l["blocks"])

            if path == "/api/run":
                if "block" in data:
                    b = blocks.get(data["block"])
                    if not b or b["kind"] != "run" or not feats["run_buttons"]:
                        return self.json(403, {"error": "Run buttons are disabled for this block."})
                    return self.json(200, app.shell.run(b["code"]))
                if not feats["terminal"]:
                    return self.json(403, {"error": "The practice terminal is turned off by your admin."})
                return self.json(200, app.shell.run(str(data.get("cmd", ""))))

            if path == "/api/save":
                b = blocks.get(data.get("block", ""))
                if not feats["save_files"] or not b or b["kind"] != "file":
                    return self.json(403, {"error": "Saving is disabled for this block."})
                name = os.path.basename(b["file"])
                if not name or name.startswith("."):
                    return self.json(400, {"error": "bad file name"})
                os.makedirs(app.workdir, exist_ok=True)
                dest = os.path.join(app.workdir, name)
                existed = os.path.exists(dest)
                if existed and not data.get("overwrite"):
                    return self.json(409, {"exists": True, "path": dest})
                with open(dest, "w", encoding="utf-8") as fh:
                    fh.write(b["code"].rstrip("\n") + "\n")
                if b["code"].startswith("#!"):
                    os.chmod(dest, 0o755)
                app.shell.cwd = app.workdir
                return self.json(200, {"ok": True, "path": dest, "overwrote": existed})

            if path == "/api/ssh/add-key":
                if not feats["key_install"]:
                    return self.json(403, {"error": "Installing keys from this app is turned off by your admin."})
                code, obj = add_key(data.get("key"))
                return self.json(code, obj)

            return self.json(404, {"error": "not found"})

    return Handler


DENIED = """<!doctype html><meta charset=utf-8><title>Slurm Onboarding</title>
<body style="font:16px system-ui;max-width:36em;margin:4em auto;padding:0 1em">
<h1>Please open this from Open OnDemand</h1>
<p>This tutorial is tied to your interactive session. Go back to
<b>My Interactive Sessions</b> in Open OnDemand and press the
<b>Connect</b> button for your Slurm Onboarding session.</p></body>"""


class ThreadedServer(socketserver.ThreadingMixIn, HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--bind", default="0.0.0.0")
    ap.add_argument("--lessons", action="append", default=[], help="lesson dir (repeatable)")
    ap.add_argument("--conf", action="append", default=[], help="lessons.conf (repeatable)")
    ap.add_argument("--workdir", default="~/slurm-onboarding")
    ap.add_argument("--timeout", type=int, default=120, help="practice command timeout (s)")
    args = ap.parse_args()
    app = App(args)
    srv = ThreadedServer((args.bind, args.port), make_handler(app))
    sys.stderr.write("Slurm onboarding listening on %s:%d\n" % (app.host, args.port))
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
