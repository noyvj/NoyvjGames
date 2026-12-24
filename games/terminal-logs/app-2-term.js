/* Terminal Logs, part 2: the terminal. The screen, the command line, the command buttons, the ending card, the rewind list and the keys. Glue only:
   every command is sent to the engine as words and the answer is drawn. */
(function () {
  "use strict";

  var A = window.TerminalLogsApp;
  var $ = A.$, el = A.el, changed = A.changed, setText = A.setText;

  function run(text) {
    var result = A.send({ action: "command", text: text });
    if (result) A.sound(result.ok ? (text.indexOf("send ") === 0 ? "success" : text.indexOf("unlock ") === 0 ? "confirm" : "click_high") : "soft_error");
    return result;
  }
  A.run = run;

  function rewind(n) {
    var result = A.send({ action: "rewind", n: n });
    if (result && result.ok) A.sound("click_low");
  }
  A.rewind = rewind;

  /* A button that types a command. */
  function commandButton(cls, label, command, key) {
    var b = A.button(cls, label, { "data-cmd": command, "data-key": key || command });
    return b;
  }

  function renderScreen() {
    var screen = $("screen");
    if (!changed(screen, JSON.stringify(A.view.screen))) return;
    A.view.screen.forEach(function (block) {
      var div = el("div", "block");
      if (block.cmd) div.appendChild(el("p", "cmd", "> " + block.cmd));
      block.lines.forEach(function (l) { div.appendChild(el("p", "out" + (l[0] ? " " + l[0] : "") + (l[0] === "daemon" ? " daemon-line" : ""), l[1])); });
      screen.appendChild(div);
    });
    var last = screen.lastElementChild;           // start of the newest output, so a long file is read from its top
    if (last) screen.scrollTop = last.offsetTop - 4;
  }

  function renderPalette() {
    var v = A.view;
    var dirs = $("dir-row");
    if (changed(dirs, v.cwd + JSON.stringify(v.dirs))) {
      v.dirs.forEach(function (d) {
        var b = commandButton("dir-btn", "/" + d.id, "list " + d.id);
        if (d.id === v.cwd) b.setAttribute("aria-current", "true");
        b.appendChild(el("span", "sub", d.new ? d.new + " new" : d.total ? "read" : "empty"));
        b.setAttribute("aria-label", "list " + d.name + ", " + (d.new ? d.new + " unread files" : "nothing unread"));
        dirs.appendChild(b);
      });
    }
    A.restoreFocus(dirs);
    setText($("cwd-label"), "/" + v.cwd);
    var files = $("file-row");
    if (changed(files, v.cwd + JSON.stringify(v.files))) {
      v.files.forEach(function (f) {
        var b = commandButton("file-btn " + f.state, (f.star ? "★ " : "") + f.name, "read " + f.path);
        b.appendChild(el("span", "sub", f.state === "locked" ? "🔒 locked" : f.state === "read" ? "✓ read" : "new"));
        files.appendChild(b);
      });
      if (!v.files.length) files.appendChild(el("p", "note", "Empty for now."));
    }
    A.restoreFocus(files);
    var doors = $("door-row");
    if (changed(doors, JSON.stringify(v.doors))) {
      v.doors.forEach(function (d) {
        var b = commandButton("door-btn" + (d.open ? " open" : d.have ? " ready" : ""), d.id, "unlock " + d.id);
        var state = d.open ? "✓ open" : d.have ? "you have the code" : "needs a code" + (d.where ? ", see " + d.where : "");
        b.appendChild(el("span", "sub", state));
        b.setAttribute("aria-disabled", String(d.open || !d.have));
        b.setAttribute("aria-label", "unlock " + d.name + ": " + state);
        doors.appendChild(b);
      });
    }
    A.restoreFocus(doors);
    renderScripts(v);
    var words = $("word-row");
    if (changed(words, v.words.join())) {
      v.words.forEach(function (w) { words.appendChild(commandButton("word-btn", w, "search " + w)); });
      if (!v.words.length) words.appendChild(el("p", "note", "Words you meet in files appear here."));
    }
    A.restoreFocus(words);
    var list = $("command-list");
    var options = v.moves.concat(v.dirs.map(function (d) { return "list " + d.id; }), v.words.map(function (w) { return "search " + w; }), ["help"]);
    if (changed(list, options.join("|"))) options.forEach(function (o) { var opt = el("option"); opt.value = o; list.appendChild(opt); });
  }

  function renderScripts(v) {
    var rows = $("script-rows");
    if (changed(rows, JSON.stringify(v.scripts))) {
      v.scripts.forEach(function (s) {
        var row = el("div", "script-row");
        var note = s.ran ? "✓ run" + (s.choice ? " (" + s.choice + ")" : "") : s.needs.length ? "needs " + s.needs.join(", ") : s.label;
        row.appendChild(el("p", "script-name", s.id + " — " + note));
        if (!s.ran) s.choices.forEach(function (c) {
          var b = commandButton("script-btn", c.label, ("run " + s.id + " " + c.id).trim());
          b.setAttribute("aria-disabled", String(!s.ready));
          b.setAttribute("aria-label", "run " + s.id + ": " + c.label);
          row.appendChild(b);
        });
        rows.appendChild(row);
      });
      if (!v.scripts.length) rows.appendChild(el("p", "note", "Read a script in /bin and it appears here."));
    }
    A.restoreFocus(rows);
    var sends = $("send-rows");
    $("send-box").hidden = !v.sends.length;
    if (changed(sends, JSON.stringify(v.sends))) {
      v.sends.forEach(function (s) {
        var row = el("div", "script-row");
        row.appendChild(el("p", "script-name", s.title + (s.needs.length ? " — needs " + s.needs.join(", ") : "")));
        var b = commandButton("script-btn", "send " + s.id, "send " + s.id);
        b.setAttribute("aria-disabled", String(!s.ready));
        row.appendChild(b);
        sends.appendChild(row);
      });
    }
    A.restoreFocus(sends);
  }

  var shownEnding = "";
  function renderEnding() {
    var e = A.view.ending;
    $("ending-card").hidden = !e;
    if (!e) { shownEnding = ""; return; }
    if (shownEnding === e.id) return;
    shownEnding = e.id;
    setText($("ending-title"), "Ending: " + e.title);
    var box = $("ending-text");
    box.textContent = "";
    e.text.forEach(function (t) { box.appendChild(el("p", null, t)); });
    e.echoes.forEach(function (t) { box.appendChild(el("p", "note", t)); });
    if (A.lastAction === "command") $("ending-card").focus();
  }

  function renderHistory() {
    var h = A.view.history;
    var list = $("history-list");
    setText($("history-summary"), h.length ? h.length + (h.length === 1 ? " step" : " steps") : "No steps yet");
    $("back-button").setAttribute("aria-disabled", String(!h.length));
    if (!changed(list, h.join("|"))) return;
    h.forEach(function (command, i) {
      var li = el("li");
      li.appendChild(el("code", null, command));
      var b = A.button("rewind-btn", "Rewind to here", { "data-rewind": String(i + 1), "data-key": "r" + i, "aria-label": "Rewind to just after " + command });
      if (i === h.length - 1) b.setAttribute("aria-disabled", "true");
      li.appendChild(b);
      list.appendChild(li);
    });
    A.restoreFocus(list);
  }

  A.wireTerm = function () {
    $("terminal-panel").addEventListener("click", function (event) {
      var t = event.target.closest("[data-cmd]");
      if (!t || t.getAttribute("aria-disabled") === "true") return;
      run(t.getAttribute("data-cmd"));
      if (!document.contains(t) && (!document.activeElement || document.activeElement === document.body)) $("screen").focus({ preventScroll: true });
    });
    $("command-form").addEventListener("submit", function (event) {
      event.preventDefault();
      var text = $("command-input").value.trim();
      if (!text) return;
      run(text);
      $("command-input").value = "";
    });
    $("help-button").addEventListener("click", function () { run("help"); $("screen").focus(); });
    $("back-button").addEventListener("click", function () { if (A.view && A.view.history.length) rewind(A.view.history.length - 1); });
    $("history-list").addEventListener("click", function (event) {
      var t = event.target.closest("[data-rewind]");
      if (t && t.getAttribute("aria-disabled") !== "true") rewind(Number(t.getAttribute("data-rewind")));
    });
    $("ending-rewind-button").addEventListener("click", function () { rewind(A.view.history.length - 1); $("terminal-panel").focus(); });
    $("ending-restart-button").addEventListener("click", function () { rewind(0); $("terminal-panel").focus(); });
    $("intro-close").addEventListener("click", function () { A.send({ action: "dismiss_intro" }); $("terminal-panel").focus(); });
    document.addEventListener("keydown", function (event) {
      if (event.ctrlKey || event.metaKey || event.altKey || !A.engine) return;
      if (/^(INPUT|SELECT|TEXTAREA)$/.test(event.target.tagName) || document.querySelector("dialog[open], .tutorial-card, .noyvj-opening")) return;
      if (event.key === "/") { event.preventDefault(); $("command-input").focus(); }
      else if (event.key === "h") { A.send({ action: "hint" }); $("hint-box").focus(); }
      else if (event.key === "z" && A.view && A.view.history.length) rewind(A.view.history.length - 1);
    });
  };
  A.renderers.push(function () { $("intro-card").hidden = !A.view.intro; }, renderScreen, renderPalette, renderEnding, renderHistory);
})();
