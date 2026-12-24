/* Pattern Match, part 2: the receiver (chapters, tapes, the pattern field and the marked lines) and the practice controls. Glue only: the engine says which
   lines are caught and where. */
(function () {
  "use strict";

  var A = window.PatternMatchApp;
  var $ = A.$, el = A.el, changed = A.changed, setText = A.setText;
  var TYPING_PAUSE = 180;          // the lines are marked after this pause; only a delay before drawing, nothing in the game is timed
  var timer = null, sayTimer = null, shownTape = null, wasCleared = null, shownMessage = "";

  function renderChapters() {
    var t = A.view.tape;
    var tabs = $("chapter-tabs");
    var active = t.practice ? null : t.chapter;
    var tabHadFocus = tabs.contains(document.activeElement);      // a rebuild must not drop a keyboard player back to the top of the page
    if (changed(tabs, active + ":" + A.view.chapters.map(function (c) { return c.done; }).join())) {
      A.view.chapters.forEach(function (chapter) {
        var b = el("button", "chapter-tab" + (chapter.number === active ? " current" : ""));
        b.type = "button";
        b.setAttribute("data-chapter", chapter.number);
        b.setAttribute("aria-pressed", String(chapter.number === active));
        b.appendChild(el("span", null, chapter.name));
        b.appendChild(el("span", "count", chapter.done + "/" + chapter.total + (chapter.done === chapter.total ? " ✓" : "")));
        tabs.appendChild(b);
      });
      if (tabHadFocus && tabs.querySelector(".current")) tabs.querySelector(".current").focus({ preventScroll: true });
    }
    var row = $("tape-row");
    var shown = A.view.chapters[(active || 1) - 1];
    var rowHadFocus = row.contains(document.activeElement);
    if (!changed(row, (active || "p") + ":" + shown.tapes.map(function (s) { return [s.cleared, s.par, s.current].join(); }).join(";"))) return;
    if (t.practice) return;
    shown.tapes.forEach(function (s) {
      var b = el("button", "tape-btn" + (s.current ? " current" : "") + (s.cleared ? " cleared" : ""));
      b.type = "button";
      b.setAttribute("data-tape", s.id);
      b.setAttribute("aria-label", "Tape " + s.number + ", " + s.title + (s.cleared ? ", cleared" : "") + (s.par ? ", par mark" : ""));
      if (s.current) b.setAttribute("aria-current", "true");
      b.appendChild(el("span", "tape-number", String(s.number)));
      b.appendChild(el("span", "tape-state", (s.cleared ? "✓" : "·") + (s.par ? "★" : "")));
      row.appendChild(b);
    });
    if (rowHadFocus && row.querySelector(".current")) row.querySelector(".current").focus({ preventScroll: true });
  }

  function lineStatus(t, row) {
    if (row.ok === null) return ["", "Waiting", "idle"];
    if (row.keep) {
      if (!row.caught) return ["✗", "Missed", "bad"];
      return row.ok ? ["✓", "Caught", "good"] : ["✗", "Wrong pull", "bad"];
    }
    return row.caught ? ["✗", "Static caught", "bad"] : ["✓", "Let through", "good"];
  }

  function lineText(row) {
    var code = el("code", "line-text");
    if (!row.span) { code.textContent = row.text; return code; }
    var a = row.span[0], b = row.span[1];
    code.appendChild(document.createTextNode(row.text.slice(0, a)));
    var mark = el("mark", a === b ? "empty-match" : null, row.text.slice(a, b));
    if (a === b) mark.setAttribute("title", "An empty match: nothing was taken");
    code.appendChild(mark);
    code.appendChild(document.createTextNode(row.text.slice(b)));
    return code;
  }

  function renderLines() {
    var t = A.view.tape;
    var list = $("lines");
    if (!changed(list, t.id + JSON.stringify(t.lines))) return;
    t.lines.forEach(function (row) {
      var s = lineStatus(t, row);
      var li = el("li", "line " + s[2] + (row.keep ? " keep" : " drop"));
      li.appendChild(el("span", "kind", row.keep ? "Keep" : "Static"));
      li.appendChild(lineText(row));
      var word = el("span", "verdict");
      if (s[0]) { var sym = el("span", "sym", s[0] + " "); sym.setAttribute("aria-hidden", "true"); word.appendChild(sym); }
      word.appendChild(document.createTextNode(s[1]));
      li.appendChild(word);
      if (t.labels.length && row.keep) {
        var pulls = el("span", "pulls");
        t.labels.forEach(function (label, i) {
          var got = row.values ? row.values[i] : null;
          var right = row.ok !== null && row.caught && row.want && got === row.want[i];
          var p = el("span", "pull " + (right ? "right" : "want"));
          p.textContent = label + ": " + (right ? got + " ✓" : "wants " + row.want[i] + (got !== null && got !== undefined ? ", got " + got : ""));
          pulls.appendChild(p);
        });
        li.appendChild(pulls);
      }
      list.appendChild(li);
    });
  }

  function renderTape() {
    var t = A.view.tape;
    setText($("chapter-intro"), t.intro);
    setText($("tape-kicker"), t.practice ? "Practice Static · code " + t.code.split("-")[1] : "Chapter " + t.chapter + ", " + t.chapter_name + " · tape " + t.number + " of 6");
    setText($("tape-title"), t.title);
    setText($("tape-story"), t.story);
    var input = $("pattern");
    // While the player is typing, their field is theirs; it is only filled when the tape or the whole game changes under it.
    if (shownTape !== t.id || document.activeElement !== input) {
      if (input.value !== t.pattern) input.value = t.pattern;
    }
    var bits = [];
    if (t.par !== null) bits.push("Par " + t.par + (t.par === 1 ? " character" : " characters"));
    if (t.best) bits.push("your shortest " + t.best.length);
    if (t.par_mark) bits.push("★ par mark");
    setText($("par-line"), bits.join(" · "));
    var status = $("status");
    var aboutPattern = A.lastAction === "type" || A.lastAction === "use";
    var text = aboutPattern && A.view.message ? A.view.message : defaultStatus(t);
    setText(status, text);
    status.className = "status" + (t.status === "error" || t.status === "tangled" ? " problem" : "") + (t.cleared_now ? " done" : "");
    $("cleared-card").hidden = !t.cleared;
    setText($("cleared-note"), t.note);
    if (shownTape === t.id && wasCleared === false && t.cleared) A.sound("level_complete");
    shownTape = t.id;
    wasCleared = t.cleared;
  }

  function defaultStatus(t) {
    if (t.status === "error" || t.status === "tangled") return t.error;
    if (t.cleared_now) return "This pattern clears the tape.";
    if (t.status === "empty") return t.cleared ? "Cleared. Type a shorter pattern to try for par." : "Type a pattern. The lines mark themselves as you type.";
    var c = t.counts, parts = [];
    if (c.missed) parts.push(c.missed + " to keep still missed");
    if (c.static) parts.push(c.static + " static still caught");
    if (c.wrong_pull) parts.push(c.wrong_pull + " pulled out the wrong thing");
    return parts.length ? parts.join(", ") + "." : "Every line you can see is right.";
  }

  function type(immediately) {
    clearTimeout(timer);
    clearTimeout(sayTimer);
    var run = function () {
      timer = null;
      var reply = A.send({ action: "type", pattern: $("pattern").value }, true);
      if (reply) sayTimer = setTimeout(function () { A.announce(reply.message); }, immediately ? 0 : 700);
    };
    if (immediately) run(); else timer = setTimeout(run, TYPING_PAUSE);
  }

  /* Anything still waiting to be marked is marked first, so leaving a tape never loses what was typed. */
  A.flush = function () { if (timer !== null) type(true); };
  A.go = function (request) { A.flush(); return A.send(request); };

  A.wireReceiver = function () {
    var input = $("pattern");
    input.addEventListener("input", function () { type(false); });
    input.addEventListener("keydown", function (e) {
      if (e.key === "Enter") { e.preventDefault(); type(true); }
      if (e.key === "Escape") { e.preventDefault(); input.blur(); }
    });
    $("wipe-button").addEventListener("click", function () {
      clearTimeout(timer); timer = null;
      input.value = "";
      A.send({ action: "wipe" });
      input.focus();
    });
    $("chapter-tabs").addEventListener("click", function (e) {
      var b = e.target.closest("[data-chapter]");
      if (!b) return;
      var chapter = A.view.chapters[Number(b.getAttribute("data-chapter")) - 1];
      var first = chapter.tapes.filter(function (s) { return !s.cleared; })[0] || chapter.tapes[0];
      A.go({ action: "tape", id: first.id });
    });
    $("tape-row").addEventListener("click", function (e) {
      var b = e.target.closest("[data-tape]");
      if (b) A.go({ action: "tape", id: b.getAttribute("data-tape") });
    });
    $("prev-button").addEventListener("click", function () { A.go({ action: "step", by: -1 }); });
    $("forward-button").addEventListener("click", function () { A.go({ action: "step", by: 1 }); });
    $("next-button").addEventListener("click", function () { A.go({ action: "next" }); });
    $("practice-button").addEventListener("click", function () { A.go({ action: "practice" }); toReceiver(); });
    var openCode = function () {
      var reply = A.go({ action: "code", code: $("code-input").value });
      if (reply && reply.ok) toReceiver(); else if (reply) A.showToast(reply.message);
    };
    $("code-button").addEventListener("click", openCode);
    $("code-input").addEventListener("keydown", function (e) { if (e.key === "Enter") { e.preventDefault(); openCode(); } });
    document.addEventListener("keydown", function (e) {
      if (e.ctrlKey || e.metaKey || e.altKey || !A.engine) return;
      var tag = (e.target.tagName || "").toLowerCase();
      if (tag === "input" || tag === "textarea" || tag === "select" || e.target.isContentEditable) return;
      if (e.key === "/") { e.preventDefault(); input.focus(); }
      else if (e.key === "[") A.go({ action: "step", by: -1 });
      else if (e.key === "]") A.go({ action: "step", by: 1 });
    });
  };
  function toReceiver() {
    if (window.NOYVJ_LAYOUT !== "pc") $("receiver-panel").scrollIntoView({ block: "start" });
    $("receiver-panel").focus({ preventScroll: true });
  }
  A.toReceiver = toReceiver;
  A.renderers.push(renderChapters, renderTape, renderLines);
})();
