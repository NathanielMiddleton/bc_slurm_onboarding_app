/* Slurm Onboarding - front end. No external libraries. */
(function () {
  "use strict";

  var TOKEN = document.querySelector('meta[name="onboard-token"]').content;
  var $ = function (id) { return document.getElementById(id); };
  var state = { data: null, li: 0, si: 0, progress: {}, history: [], hpos: 0 };

  // ---------------------------------------------------------- storage (optional)
  function load(key, dflt) {
    try { var v = localStorage.getItem(key); return v ? JSON.parse(v) : dflt; } catch (e) { return dflt; }
  }
  function save(key, val) { try { localStorage.setItem(key, JSON.stringify(val)); } catch (e) {} }

  // ---------------------------------------------------------- api
  function api(path, body) {
    var opt = { credentials: "same-origin", headers: { "X-Onboard-Token": TOKEN } };
    if (body !== undefined) {
      opt.method = "POST";
      opt.headers["Content-Type"] = "application/json";
      opt.body = JSON.stringify(body);
    }
    return fetch(path, opt).then(function (r) {
      return r.json().then(function (j) { j._status = r.status; return j; });
    });
  }

  function toast(msg) {
    var t = $("toast");
    t.textContent = msg;
    t.classList.add("on");
    clearTimeout(t._h);
    t._h = setTimeout(function () { t.classList.remove("on"); }, 2200);
  }

  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }

  // ---------------------------------------------------------- boot
  function boot() {
    var theme = load("onboard.theme", null);
    if (theme) document.documentElement.setAttribute("data-theme", theme);
    state.progress = load("onboard.progress", {});
    state.history = load("onboard.history", []);
    state.hpos = state.history.length;

    api("api/lessons").then(function (d) {
      if (d._status !== 200) { $("slide").innerHTML = "<h2>Could not load lessons</h2>"; return; }
      state.data = d;
      $("siteName").textContent = d.site.name + (d.site.tagline ? " \u00b7 " + d.site.tagline : "");
      document.title = "Slurm Onboarding \u00b7 " + d.site.name;
      $("sessionChip").innerHTML = '<span class="live"></span>job <b>' + esc(d.session.job_id) +
        "</b> on <b>" + esc(d.session.host.split(".")[0]) + "</b>";
      if (d.shell_url) { $("fullShell").href = d.shell_url; $("fullShell").hidden = false; }
      if (!d.features.terminal && !d.features.run_buttons) $("toggleTerm").hidden = true;
      if (!d.features.terminal) {
        $("termInput").disabled = true;
        $("termInput").placeholder = "Free typing is turned off here - use the Run buttons on the slides.";
      }
      var foot = [];
      if (d.site.docs_url) foot.push('<a href="' + esc(d.site.docs_url) + '" target="_blank" rel="noopener">Cluster documentation &#8599;</a>');
      if (d.site.support) foot.push("Help: " + esc(d.site.support));
      foot.push("Your files: <code>" + esc(d.session.workdir) + "</code>");
      $("sidebarFoot").innerHTML = foot.join("<br>");
      if (!d.lessons.length) { $("slide").innerHTML = "<h2>No lessons are enabled.</h2><p>Ask your admin to check <code>lessons.conf</code>.</p>"; return; }
      buildNav();
      fromHash() || go(0, 0);
    });
  }

  // ---------------------------------------------------------- navigation
  function buildNav() {
    var ol = $("lessonList"), html = "", section = null;
    state.data.lessons.forEach(function (l, i) {
      if (l.section && l.section !== section) {
        section = l.section;
        html += '<li class="lesson-section">' + esc(section) + "</li>";
      }
      html += '<li><button class="lesson-item" data-i="' + i + '"><span class="lesson-num">' + (i + 1) +
        "</span><span>" + esc(l.title) +
        (l.minutes ? '<span class="lesson-min">' + esc(l.minutes) + " min</span>" : "") + "</span></button></li>";
    });
    ol.innerHTML = html;
    ol.addEventListener("click", function (e) {
      var b = e.target.closest(".lesson-item");
      if (b) { go(+b.dataset.i, 0); if (window.innerWidth <= 820) document.body.classList.remove("nav-open"); }
    });
    refreshNav();
  }

  function refreshNav() {
    var ls = state.data.lessons, done = 0;
    document.querySelectorAll(".lesson-item").forEach(function (b) {
      var i = +b.dataset.i, l = ls[i];
      var isDone = (state.progress[l.id] || 0) >= l.slides.length - 1;
      if (isDone) done++;
      b.classList.toggle("done", isDone);
      b.classList.toggle("active", i === state.li);
      if (isDone) b.querySelector(".lesson-num").textContent = "\u2713";
      else b.querySelector(".lesson-num").textContent = i + 1;
    });
    $("progressSummary").innerHTML = done + " of " + ls.length + " lessons complete" +
      '<div class="progress-bar"><span style="width:' + Math.round(100 * done / ls.length) + '%"></span></div>';
  }

  function go(li, si) {
    var ls = state.data.lessons;
    if (li < 0 || li >= ls.length) return;
    var l = ls[li];
    si = Math.max(0, Math.min(si, l.slides.length - 1));
    state.li = li; state.si = si;
    state.progress[l.id] = Math.max(state.progress[l.id] || 0, si);
    save("onboard.progress", state.progress);

    var el = $("slide");
    el.innerHTML = l.slides[si];
    el.scrollTop = 0;
    el.style.animation = "none"; void el.offsetWidth; el.style.animation = "";
    decorate(el);

    $("lessonTitle").textContent = (li + 1) + ". " + l.title;
    $("slideCount").textContent = (si + 1) + " / " + l.slides.length;
    $("dots").innerHTML = l.slides.map(function (_, i) {
      return '<button data-s="' + i + '" class="' + (i === si ? "on" : "") + '" aria-label="Slide ' + (i + 1) + '"></button>';
    }).join("");
    $("prev").disabled = li === 0 && si === 0;
    var last = li === ls.length - 1 && si === l.slides.length - 1;
    $("next").disabled = last;
    $("next").innerHTML = si === l.slides.length - 1 && !last ? "Next lesson &rarr;" : "Next &rarr;";
    history.replaceState(null, "", "#" + l.id + "/" + (si + 1));
    refreshNav();
  }

  function step(d) {
    var ls = state.data.lessons, l = ls[state.li];
    var si = state.si + d;
    if (si >= l.slides.length) return go(state.li + 1, 0);
    if (si < 0) { if (state.li > 0) go(state.li - 1, ls[state.li - 1].slides.length - 1); return; }
    go(state.li, si);
  }

  function fromHash() {
    var m = /^#([^/]+)\/(\d+)$/.exec(location.hash);
    if (!m) return false;
    var ls = state.data.lessons;
    for (var i = 0; i < ls.length; i++) if (ls[i].id === decodeURIComponent(m[1])) { go(i, +m[2] - 1); return true; }
    return false;
  }

  // ---------------------------------------------------------- slide decorations
  function decorate(root) {
    var f = state.data.features;
    root.querySelectorAll(".code").forEach(function (box) {
      var bar = box.querySelector(".code-actions"), kind = box.dataset.kind, id = box.dataset.block;
      var code = box.querySelector("code").innerText;
      addBtn(bar, "Copy", "", function () {
        copy(code.replace(/^\$ /gm, ""));
      });
      if (kind === "run" && f.run_buttons) {
        addBtn(bar, "\u25B6 Run", "run", function () { runBlock(id, code); });
      }
      if (kind === "file" && f.save_files) {
        addBtn(bar, "\u2913 Save to " + state.data.session.workdir, "run", function () { saveBlock(id); });
      }
    });
    root.querySelectorAll("[data-widget]").forEach(function (w) {
      var fn = WIDGETS[w.dataset.widget];
      if (fn) fn(w); else w.innerHTML = "<em>Unknown widget: " + esc(w.dataset.widget) + "</em>";
    });
  }

  function addBtn(bar, label, cls, fn) {
    var b = document.createElement("button");
    b.textContent = label; b.className = cls; b.type = "button";
    b.addEventListener("click", fn);
    bar.appendChild(b);
  }

  function copy(text) {
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(function () { toast("Copied"); });
    } else {
      var ta = document.createElement("textarea");
      ta.value = text; document.body.appendChild(ta); ta.select();
      try { document.execCommand("copy"); toast("Copied"); } catch (e) {}
      ta.remove();
    }
  }

  // ---------------------------------------------------------- terminal
  function openTerm() {
    $("terminal").hidden = false;
    if (!$("termInput").disabled) $("termInput").focus();
  }

  function termLine(text, cls) {
    var out = $("termOut"), d = document.createElement("div");
    if (cls) d.className = cls;
    d.textContent = text;
    out.appendChild(d);
    out.scrollTop = out.scrollHeight;
    return d;
  }

  function showResult(r, busy) {
    busy.classList.remove("busy");
    if (r._status !== 200) { busy.className = "err"; busy.textContent = r.error || "Error"; return; }
    busy.textContent = r.output.replace(/\n$/, "");
    if (r.rc !== 0) busy.classList.add(r.refused ? "info" : "err");
    if (r.rc !== 0 && !r.refused) termLine("[exit code " + r.rc + "]", "info");
    if (r.cwd) $("termCwd").textContent = r.cwd;
    $("termOut").scrollTop = $("termOut").scrollHeight;
  }

  function runBlock(id, code) {
    openTerm();
    termLine(code.replace(/^\$ /gm, ""), "cmd");
    var busy = termLine("", "busy");
    api("api/run", { block: id }).then(function (r) { showResult(r, busy); });
  }

  function runCmd(cmd) {
    termLine(cmd, "cmd");
    var busy = termLine("", "busy");
    api("api/run", { cmd: cmd }).then(function (r) { showResult(r, busy); });
  }

  function saveBlock(id, overwrite) {
    api("api/save", { block: id, overwrite: !!overwrite }).then(function (r) {
      if (r._status === 409) {
        if (confirm(r.path + " already exists. Replace it?")) saveBlock(id, true);
        return;
      }
      if (r._status !== 200) { toast(r.error || "Could not save"); return; }
      toast("Saved " + r.path);
      openTerm();
      termLine("saved " + r.path + (r.overwrote ? " (replaced)" : "") + " - the terminal is now in that folder", "info");
      $("termCwd").textContent = r.path.replace(/\/[^/]+$/, "");
    });
  }

  $("termForm").addEventListener("submit", function (e) {
    e.preventDefault();
    var inp = $("termInput"), cmd = inp.value.trim();
    if (!cmd) return;
    if (cmd === "clear") { $("termOut").innerHTML = ""; inp.value = ""; return; }
    state.history.push(cmd);
    state.history = state.history.slice(-200);
    state.hpos = state.history.length;
    save("onboard.history", state.history);
    inp.value = "";
    runCmd(cmd);
  });
  $("termInput").addEventListener("keydown", function (e) {
    if (e.key === "ArrowUp" || e.key === "ArrowDown") {
      e.preventDefault();
      state.hpos = Math.max(0, Math.min(state.history.length, state.hpos + (e.key === "ArrowUp" ? -1 : 1)));
      this.value = state.history[state.hpos] || "";
    }
  });

  // resize terminal
  (function () {
    var startY, startH, term = $("terminal");
    $("termResize").addEventListener("mousedown", function (e) {
      startY = e.clientY; startH = term.offsetHeight;
      function mv(ev) { term.style.height = Math.max(120, Math.min(window.innerHeight - 160, startH + startY - ev.clientY)) + "px"; }
      function up() { document.removeEventListener("mousemove", mv); document.removeEventListener("mouseup", up); }
      document.addEventListener("mousemove", mv); document.addEventListener("mouseup", up);
    });
  })();

  // ---------------------------------------------------------- widgets
  // Embed in any lesson with:  <div data-widget="NAME"></div>
  var WIDGETS = {
    "ssh-keys": function (el) {
      var allowAdd = state.data.features.key_install;
      el.className = "widget";
      el.innerHTML = "<h4>Your SSH setup on this cluster</h4><div class=checks>Checking\u2026</div>" +
        (allowAdd ? '<h4 style="margin-top:14px">Install a public key</h4>' +
          '<p style="margin:.2em 0 .5em;font-size:.92em">Paste the <b>one line</b> from your laptop\'s <code>~/.ssh/id_ed25519.pub</code> (the file ending in <code>.pub</code>).</p>' +
          '<textarea placeholder="ssh-ed25519 AAAAC3Nza... you@laptop"></textarea>' +
          '<div style="margin-top:8px"><button class="btn btn-primary small" type="button">Add to authorized_keys</button></div>' +
          '<div class="msg"></div>' : "");
      function refresh() {
        api("api/ssh/status").then(function (s) {
          var h = s.checks.map(function (c) {
            return '<div class="check-row ' + (c.ok ? "ok" : "bad") + '"><span class="mark">' + (c.ok ? "\u2713" : "\u2717") +
              "</span><span>" + esc(c.what) + ' <span class="detail">' + esc(c.detail) + "</span>" +
              (c.ok ? "" : '<br><span class="detail">fix:</span> <code title="click to copy">' + esc(c.fix) + "</code>") + "</span></div>";
          }).join("");
          h += s.keys.length
            ? '<div style="margin-top:8px;font-size:.92em">' + s.keys.length + " key(s) currently allowed to log in as you:</div><ol class=keylist>" +
              s.keys.map(function (k) { return "<li>" + esc(k.fingerprint) + "</li>"; }).join("") + "</ol>"
            : '<div style="margin-top:8px;font-size:.92em">No keys in <code>~/.ssh/authorized_keys</code> yet.</div>';
          el.querySelector(".checks").innerHTML = h;
          el.querySelectorAll(".check-row code").forEach(function (c) { c.onclick = function () { copy(c.textContent); }; });
        });
      }
      refresh();
      if (allowAdd) {
        el.querySelector("button").addEventListener("click", function () {
          var msg = el.querySelector(".msg");
          api("api/ssh/add-key", { key: el.querySelector("textarea").value }).then(function (r) {
            msg.className = "msg " + (r.ok ? "ok" : "bad");
            msg.textContent = r.ok ? r.message + (r.fingerprint ? "  (" + r.fingerprint + ")" : "") : r.error;
            if (r.ok) { el.querySelector("textarea").value = ""; refresh(); }
          });
        });
      }
    }
  };

  // ---------------------------------------------------------- chrome
  $("prev").onclick = function () { step(-1); };
  $("next").onclick = function () { step(1); };
  $("dots").onclick = function (e) { if (e.target.dataset.s) go(state.li, +e.target.dataset.s); };
  $("toggleTerm").onclick = function () { var t = $("terminal"); t.hidden ? openTerm() : (t.hidden = true); };
  $("termClose").onclick = function () { $("terminal").hidden = true; };
  $("termClear").onclick = function () { $("termOut").innerHTML = ""; };
  $("toggleNav").onclick = function () {
    document.body.classList.toggle(window.innerWidth <= 820 ? "nav-open" : "nav-hidden");
  };
  $("toggleTheme").onclick = function () {
    var cur = document.documentElement.getAttribute("data-theme") ||
      (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
    var nxt = cur === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", nxt);
    save("onboard.theme", nxt);
  };
  function togglePresent() {
    document.body.classList.toggle("present");
    if (document.body.classList.contains("present") && document.documentElement.requestFullscreen) {
      document.documentElement.requestFullscreen().catch(function () {});
    } else if (document.fullscreenElement) { document.exitFullscreen(); }
  }
  $("toggleFull").onclick = togglePresent;
  document.addEventListener("fullscreenchange", function () {
    if (!document.fullscreenElement) document.body.classList.remove("present");
  });
  document.addEventListener("keydown", function (e) {
    if (!state.data || /INPUT|TEXTAREA/.test(document.activeElement.tagName) || e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.key === "ArrowRight" || e.key === "PageDown" || (e.key === " " && !e.shiftKey)) { e.preventDefault(); step(1); }
    else if (e.key === "ArrowLeft" || e.key === "PageUp") { e.preventDefault(); step(-1); }
    else if (e.key === "f") togglePresent();
    else if (e.key === "t") { e.preventDefault(); $("toggleTerm").click(); }
    else if (e.key === "l") $("toggleNav").click();
  });
  window.addEventListener("hashchange", function () { if (state.data) fromHash(); });

  boot();
})();
