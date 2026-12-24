/* Tern Locker, part 3: the bench. Job and seat choosers, the player's own half (panel or manual), Pim, the answer widgets, hints, the invite box and the
   Vault Wall. Glue only: the engine decides what each seat may see and whether an answer is right. */
(function () {
  "use strict";

  var A = window.KeepTalkingApp;
  var $ = A.$, el = A.el, button = A.button, setText = A.setText, send = function (r) { return A.send(r); };
  var draft = { key: "", list: [], text: "" };

  var SEATS = [
    ["solo", "panel", "Solo: I see the panel"], ["solo", "manual", "Solo: I hold the manual"],
    ["pair", "panel", "With a friend: panel"], ["pair", "manual", "With a friend: manual"]
  ];

  function chapterOfView() { var c = A.view.job.chapter; return c === null ? -1 : c; }

  function renderJobs() {
    var v = A.view, tabs = $("chapter-tabs"), row = $("job-row"), here = chapterOfView();
    var counts = v.chapters.map(function (_n, c) { return v.wall.filter(function (w) { return w.chapter === c && w.done; }).length; });
    if (A.changed(tabs, here + ":" + counts.join(","))) {
      v.chapters.forEach(function (label, c) {
        var b = button("chapter-tab" + (c === here ? " current" : ""), null, { "data-key": "chapter" + c, "aria-pressed": "false" });
        b.removeAttribute("aria-pressed");
        if (c === here) b.setAttribute("aria-current", "true");
        b.appendChild(el("span", null, label));
        b.appendChild(el("span", "count", counts[c] + "/6 open"));
        b.addEventListener("click", function () { send({ action: "job", id: "c" + (c + 1) + "j1" }); });
        tabs.appendChild(b);
      });
      A.restoreFocus(tabs);
    }
    var list = v.wall.filter(function (w) { return w.chapter === here; });
    if (A.changed(row, here + ":" + v.job.id + list.map(function (w) { return w.done ? 1 : 0; }).join(""))) {
      list.forEach(function (w, j) {
        var b = button("job-btn" + (w.done ? " done" : "") + (w.id === v.job.id ? " current" : ""), null,
          { "data-key": "job" + w.id, "data-job": w.id, "aria-label": "Job " + (j + 1) + ", " + w.title + (w.done ? ", open" : ", sealed") });
        if (w.id === v.job.id) b.setAttribute("aria-current", "true");
        b.appendChild(el("span", null, String(j + 1)));
        b.appendChild(el("span", "job-state", w.done ? "open" : "sealed"));
        b.addEventListener("click", function () { send({ action: "job", id: w.id }); });
        row.appendChild(b);
      });
      A.restoreFocus(row);
    }
    setText($("job-kicker"), v.job.chapter_name + " \u00b7 code " + v.job.code);
    setText($("job-title"), v.job.title + (v.job.done ? " (open)" : ""));
    setText($("chapter-intro"), v.job.chapter_intro);
  }

  function inviteLink() {
    var base = location.href.split("#")[0].split("?")[0].replace(/pc\.html$/, "index.html");
    return base + "?" + A.view.invite.query + "#play";
  }

  function renderSeats() {
    var v = A.view, row = $("seat-row");
    if (A.changed(row, v.mode + v.seat)) {
      SEATS.forEach(function (s) {
        var b = button(null, s[2], { "data-key": "seat" + s[0] + s[1], "data-seat": s[0] + "-" + s[1], "aria-pressed": String(v.mode === s[0] && v.seat === s[1]) });
        b.addEventListener("click", function () { send({ action: "seat", mode: s[0], seat: s[1] }); });
        row.appendChild(b);
      });
      A.restoreFocus(row);
    }
    $("invite-box").hidden = v.mode !== "pair";
    if (v.mode === "pair") {
      setText($("invite-code"), v.invite.code);
      setText($("invite-note"), "Your partner takes the " + v.invite.partner_seat + ". Send them this link, or read them the code and tell them which half to choose.");
      $("invite-link").value = inviteLink();
    }
    var tabs = $("module-tabs");
    if (A.changed(tabs, v.job.id + v.module.i + v.job.modules.map(function (m) { return m.solved; }).join(","))) {
      v.job.modules.forEach(function (m) {
        var b = button("module-tab" + (m.solved ? " opened" : "") + (m.i === v.module.i ? " current" : ""), (m.i + 1) + ". " + m.name + (m.solved ? " \u2713" : ""),
          { "data-key": "module" + m.i, "data-module": String(m.i) });
        if (m.i === v.module.i) b.setAttribute("aria-current", "true");
        b.addEventListener("click", function () { send({ action: "module", i: m.i }); });
        tabs.appendChild(b);
      });
      A.restoreFocus(tabs);
    }
  }

  function renderHalf() {
    var v = A.view, m = v.module, box = $("half");
    setText($("half-heading"), m.name + ": your half, the " + v.seat);
    if (!A.changed(box, v.job.id + "/" + m.i + "/" + v.seat)) return;
    if (m.panel) A.draw(box, m.kind, m.panel);
    else m.manual.forEach(function (page) {
      var part = el("div", "manual-page");
      part.appendChild(A.richEl("h4", null, page.title));
      page.lines.forEach(function (line) { part.appendChild(A.richEl("p", null, line)); });
      if (page.list.length) {
        var list = el("ul");
        page.list.forEach(function (line) { list.appendChild(A.richEl("li", null, line)); });
        part.appendChild(list);
      }
      box.appendChild(part);
    });
  }

  function renderPim() {
    var v = A.view, m = v.module, box = $("pim-box");
    box.hidden = !m.pim;
    if (!m.pim) return;
    setText($("pim-intro"), v.seat === "panel" ? "Pim, a small maintenance bot, has the manual. Ask what the sheet says." : "Pim, a small maintenance bot, is looking at the panel. Ask what it sees.");
    var list = $("pim-questions");
    if (A.changed(list, v.job.id + "/" + m.i + "/" + v.seat + m.pim.questions.map(function (q) { return q.asked ? 1 : 0; }).join(""))) {
      m.pim.questions.forEach(function (q) {
        var b = button(q.asked ? "asked" : "", q.text, { "data-key": "ask" + q.id, "data-q": q.id });
        b.addEventListener("click", function () { send({ action: "ask", q: q.id }); });
        list.appendChild(b);
      });
      A.restoreFocus(list);
    }
    var log = $("pim-log");
    if (A.changed(log, m.pim.log.map(function (l) { return l.q; }).join("|") + v.job.id + m.i)) {
      m.pim.log.forEach(function (entry) {
        var li = el("li");
        li.appendChild(el("span", "pim-q", "You: " + A.plain(entry.q)));
        li.appendChild(A.richEl("span", null, "Pim: " + entry.a));
        log.appendChild(li);
      });
      log.scrollTop = log.scrollHeight;
      if (A.lastAction === "ask" && m.pim.log.length) A.announce("Pim says: " + m.pim.log[m.pim.log.length - 1].a);
    }
  }

  // ---- the answer widgets: what is being typed lives here until "Enter" sends it ----
  function words(entry) {
    var byValue = {};
    (entry.options || []).forEach(function (o) { byValue[o.value] = o.text; });
    return draft.list.map(function (x) { return byValue[x]; }).join(", ");
  }
  function draftLine() {
    var line = $("draft-line");
    if (line) setText(line, draft.list.length ? "So far: " + words(A.view.module.entry) : "Nothing chosen yet.");
  }
  function submit(value) { send({ action: "answer", value: value }); }

  function renderEntry() {
    var v = A.view, m = v.module, entry = m.entry, box = $("entry"), key = v.job.id + "/" + m.i + "/" + v.seat + v.mode;
    setText($("entry-label"), entry.label);
    if (draft.key !== key) draft = { key: key, list: [], text: "" };
    if (!A.changed(box, key)) { draftLine(); return; }
    if (entry.type === "pick") {
      entry.options.forEach(function (o) {
        var b = button(null, o.text, { "data-key": "pick" + o.value, "data-value": o.value });
        b.addEventListener("click", function () { submit(o.value); });
        box.appendChild(b);
      });
    } else if (entry.type === "numbers") {
      var selects = entry.slots.map(function (label, i) {
        var wrap = el("label", null, label), select = el("select");
        select.setAttribute("data-key", "num" + i);
        select.id = "answer-slot-" + i;
        select.appendChild(new Option("?", ""));
        for (var n = entry.min; n <= entry.max; n++) select.appendChild(new Option(String(n), String(n)));
        wrap.appendChild(select);
        box.appendChild(wrap);
        return select;
      });
      var go = button("primary", "Enter", { "data-key": "enter", "data-testid": "keep-talking-enter" });
      go.addEventListener("click", function () {
        submit(selects.map(function (s) { return s.value; }).join(entry.join === "" ? "" : ","));
      });
      box.appendChild(go);
    } else {
      var limit = entry.type === "sequence" ? entry.slots : 16;
      entry.options.forEach(function (o) {
        var b = button(null, null, { "data-key": "opt" + o.value, "data-value": o.value });
        if (o.glyph) { b.appendChild(A.glyph(o.glyph)); b.appendChild(document.createTextNode("\u00a0")); }
        b.appendChild(document.createTextNode(o.text));
        b.addEventListener("click", function () {
          if (draft.list.length >= limit || (entry.type === "sequence" && draft.list.indexOf(o.value) !== -1)) return;
          draft.list.push(o.value);
          draftLine();
          A.announce("Added " + o.text + ". " + words(entry));
        });
        box.appendChild(b);
      });
      var line = el("p", "draft");
      line.id = "draft-line";
      box.appendChild(line);
      var undo = button(null, "Undo", { "data-key": "undo", id: "undo-button" });
      undo.addEventListener("click", function () { draft.list.pop(); draftLine(); });
      var clear = button(null, "Clear", { "data-key": "clear" });
      clear.addEventListener("click", function () { draft.list = []; draftLine(); });
      var enter = button("primary", "Enter", { "data-key": "enter", "data-testid": "keep-talking-enter" });
      enter.addEventListener("click", function () { submit(draft.list.join(entry.type === "moves" ? "" : ",")); });
      [undo, clear, enter].forEach(function (b) { box.appendChild(b); });
      draftLine();
    }
    A.restoreFocus(box);
  }

  function renderStatus() {
    var v = A.view, m = v.module, status = $("answer-status");
    if (A.lastAction === "answer") {
      setText(status, v.message);
      status.classList.toggle("problem", !v.ok);
      A.sound(v.ok ? "success" : "soft_error");
    } else if (A.lastAction !== "hint" && A.lastAction !== "ask") {
      setText(status, v.ok ? "" : v.message);
      status.classList.toggle("problem", !v.ok);
    }
    setText($("tries-line"), m.tries ? "Answers entered here: " + m.tries + ". Tries cost nothing." : "");
    $("opened-card").hidden = !m.solved;
    if (m.solved) {
      setText($("opened-title"), v.job.done ? "The door is open." : "This module is open.");
      var line = $("opened-words");
      line.textContent = "";
      A.rich(line, m.opened_with);
      $("next-module-button").hidden = v.job.done;
    }
  }

  function renderHints() {
    var h = A.view.module.hint;
    $("hint-button").textContent = ["Would you like a suggestion?", "Another step: the hint", "Another step: the answer step", "All three steps are open"][h.rung];
    $("hint-button").setAttribute("aria-disabled", String(h.rung >= 3));
    [["hint-nudge", h.nudge], ["hint-hint", h.hint]].forEach(function (pair) {
      var node = $(pair[0]);
      node.hidden = !pair[1];
      node.textContent = "";
      if (pair[1]) A.rich(node, pair[1]);
    });
    var list = $("hint-answer");
    list.hidden = !h.answer.length;
    list.textContent = "";
    h.answer.forEach(function (line) { list.appendChild(A.richEl("li", null, line)); });
  }

  function renderStats() {
    var v = A.view, s = v.stats;
    setText($("stat-jobs"), s.jobs + "/36");
    setText($("stat-modules"), String(s.modules));
    setText($("stat-friend"), String(s.friend));
    setText($("stat-pim"), String(s.pim));
    $("intro-card").hidden = !v.intro;
    var list = $("goals-list");
    if (A.changed(list, v.goals.map(function (g) { return g.id + g.have; }).join(","))) {
      v.goals.forEach(function (g) {
        var li = el("li");
        li.appendChild(el("strong", null, g.label));
        var bar = el("span", "bar"), fill = el("span", "bar-fill");
        bar.setAttribute("aria-hidden", "true");
        fill.style.width = Math.round(100 * g.have / g.need) + "%";
        bar.appendChild(fill);
        li.appendChild(bar);
        li.appendChild(el("span", "goal-count", g.have + "/" + g.need));
        li.appendChild(el("span", "note", g.description));
        list.appendChild(li);
      });
      if (!v.goals.length) list.appendChild(el("li", null, "Every achievement is earned. The wall is yours."));
    }
  }

  function renderWall() {
    var v = A.view, holder = $("wall-holder");
    var open = v.wall.filter(function (w) { return w.done; }).length, both = v.wall.filter(function (w) { return w.pair; }).length;
    setText($("wall-summary"), open + " of 36 lockers open. " + both + " marked \"two\": opened from a two-player seat.");
    if (!A.changed(holder, v.job.id + v.wall.map(function (w) { return (w.done ? 1 : 0) + (w.pair ? 2 : 0); }).join(""))) return;
    v.chapters.forEach(function (label, c) {
      holder.appendChild(el("h3", "wall-chapter", label));
      var grid = el("div", "wall-grid");
      v.wall.filter(function (w) { return w.chapter === c; }).forEach(function (w, j) {
        var state = w.done ? (w.pair ? "two" : "open") : "shut";
        var b = button("locker" + (w.done ? " open" : "") + (w.id === v.job.id ? " current" : ""), null,
          { "data-key": "locker" + w.id, "aria-label": w.title + ", " + (w.done ? "open" : "sealed") + (w.pair ? ", opened with two" : "") });
        b.appendChild(el("span", null, String(c * 6 + j + 1)));
        b.appendChild(el("span", null, state));
        b.addEventListener("click", function () { send({ action: "job", id: w.id }); $("case-panel").focus(); $("case-panel").scrollIntoView({ block: "start" }); });
        grid.appendChild(b);
      });
      holder.appendChild(grid);
    });
    A.restoreFocus(holder);
  }

  function nextModule() {
    var v = A.view, open = v.job.modules.filter(function (m) { return !m.solved; });
    if (!open.length) return;
    var after = open.filter(function (m) { return m.i > v.module.i; });
    send({ action: "module", i: (after[0] || open[0]).i });
  }

  function joinTyped() {
    send({ action: "join", code: $("code-input").value, role: $("join-role").value });
  }

  function copyLink() {
    var field = $("invite-link"), said = function (text) { setText($("copy-status"), text); A.announce(text); };
    var fallback = function () { field.focus(); field.select(); said("Press copy on your device: the link is selected."); };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(field.value).then(function () { said("Invite link copied."); }, fallback);
    else fallback();
  }

  A.wireBench = function () {
    $("next-module-button").addEventListener("click", nextModule);
    $("prev-button").addEventListener("click", function () { send({ action: "step", by: -1 }); });
    $("forward-button").addEventListener("click", function () { send({ action: "step", by: 1 }); });
    $("next-button").addEventListener("click", function () { send({ action: "next" }); });
    $("practice-button").addEventListener("click", function () { send({ action: "practice" }); });
    $("code-button").addEventListener("click", function () { send({ action: "code", code: $("code-input").value }); });
    $("join-button").addEventListener("click", joinTyped);
    $("copy-link-button").addEventListener("click", copyLink);
    $("hint-button").addEventListener("click", function () { send({ action: "hint" }); });
    $("intro-close").addEventListener("click", function () { send({ action: "dismiss_intro" }); });
    document.addEventListener("keydown", function (e) {
      if (!A.view || e.ctrlKey || e.metaKey || e.altKey) return;
      var t = e.target;
      if (t && (t.tagName === "INPUT" || t.tagName === "SELECT" || t.tagName === "TEXTAREA" || t.isContentEditable)) return;
      if (document.querySelector('[role="dialog"]:not([hidden])')) return;
      var key = e.key;
      var arrows = { ArrowUp: "U", ArrowDown: "D", ArrowLeft: "L", ArrowRight: "R" };
      if (key === "[") send({ action: "step", by: -1 });
      else if (key === "]") send({ action: "step", by: 1 });
      else if (key === "h") send({ action: "hint" });
      else if (key === "n") { e.preventDefault(); var first = $("entry").querySelector("button, select"); if (first) first.focus(); }
      else if (arrows[key] && A.view.module.entry.type === "moves" && $("entry").contains(t)) {
        e.preventDefault();
        var b = $("entry").querySelector('[data-value="' + arrows[key] + '"]');
        if (b) b.click();
      }
    });
  };
  A.renderers.push(renderJobs, renderSeats, renderHalf, renderPim, renderEntry, renderStatus, renderHints, renderStats, renderWall);
})();
