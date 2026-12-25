/* The Quiet Program, part 2: tonight's Evening: Wick, the net with its envelopes, the messages, the advice buttons, the lines waiting to be sent,
   the result, the Evening picker and the keys. Glue only: what a button may do comes from the engine. */
(function () {
  "use strict";

  var A = window.QuietProgramApp;
  var $ = A.$, el = A.el, changed = A.changed, setText = A.setText, button = A.button;
  var GRADE_WORDS = { delivered: "delivered", mostly: "mostly delivered", quiet: "kept quietly" };
  var GRADE_MARK = { delivered: "✓", mostly: "~", quiet: "·", "": "" };

  A.go = function (request) {
    var result = A.send(request);
    if (!result) return;
    if (!result.ok) A.sound("soft_error");
    else if (request.action === "say") A.sound("tap");
    else if (request.action === "send") A.sound("confirm");
    var over = result.evening.result;
    if (result.ok && over && (request.action === "send" || request.action === "route") && over.grade === "delivered") {
      document.dispatchEvent(new CustomEvent("noyvj-level-complete"));
    }
  };

  function renderWick() {
    var ev = A.view.evening;
    setText($("ev-kicker"), "Chapter " + ev.chapter + ": " + ev.chapter_name + " · Evening " + ev.number + " of 6 · near " + ev.home);
    setText($("ev-title"), ev.name);
    setText($("wick-mood"), "Wick: " + ev.mood.words);
    var lamps = $("wick-lamps").children;
    for (var i = 0; i < lamps.length; i++) lamps[i].classList.toggle("on", i < ev.mood.lamps);
    setText($("wick-says"), ev.result ? ev.result.reply : ev.hello);
    var list = $("fault-list");
    if (changed(list, ev.id + ev.faults.map(function (f) { return f.id; }).join(","))) {
      ev.faults.forEach(function (f) {
        var li = el("li");
        li.appendChild(el("strong", null, f.name + ". "));
        li.appendChild(document.createTextNode(f.rule));
        list.appendChild(li);
      });
      if (!ev.faults.length) list.appendChild(el("li", null, ev.clear_note));
    }
    var line = "Beat " + Math.min(ev.beat, ev.beats) + " of " + ev.beats + " · Wick can hold " + ev.room + (ev.room === 1 ? " line" : " lines") +
      " this beat (" + ev.used + " used)";
    if (ev.repeating) line += " · repeating itself";
    if (ev.remembering) line += " · holding on: nothing is lost this beat";
    if (ev.beat % 2 === 0) line += " · flickering lines are dark";
    setText($("beat-line"), ev.over ? "The Evening is over after beat " + (ev.beat - 1) + "." : line);
  }

  // ---- the net: a drawing with station names and envelopes laid over it ----
  function place(node, at) { node.style.left = at.x + "%"; node.style.top = at.y + "%"; }

  function renderNet() {
    var ev = A.view.evening, net = $("net");
    net.style.setProperty("--ratio", ev.ratio);
    var art = $("net-art");
    var sig = ev.id + ":" + (ev.beat % 2);
    if (art.dataset.sig !== sig) { art.dataset.sig = sig; art.innerHTML = ev.svg; }
    var names = $("net-names");
    if (changed(names, ev.id + ev.stations.map(function (s) { return s.wants.join("") + "/" + s.got.join(""); }).join(","))) {
      ev.stations.forEach(function (s) {
        var tag = el("span", "station-name");
        tag.appendChild(el("span", null, s.name));
        if (s.wants.length || s.got.length) {
          var marks = s.wants.map(function (m) { return "◎" + m; }).concat(s.got.map(function (m) { return "✓" + m; }));
          tag.appendChild(el("span", "station-wants", marks.join(" ")));
        }
        place(tag, s);
        names.appendChild(tag);
      });
    }
    var layer = $("net-envelopes"), seen = {}, stack = {};
    ev.envelopes.forEach(function (e) {
      var node = layer.querySelector('[data-key="' + e.key + '"]');
      if (!node) {
        node = el("span", "envelope");
        node.setAttribute("data-key", e.key);
        var twin = layer.querySelector('[data-msg="' + e.key.split(":")[0] + ":" + e.msg + '"]');
        if (twin) { node.style.left = twin.style.left; node.style.top = twin.style.top; }
        node.setAttribute("data-msg", e.key.split(":")[0] + ":" + e.msg);
        layer.appendChild(node);
        void node.offsetWidth;
      }
      seen[e.key] = true;
      setText(node, (e.done ? "✓" : "") + e.msg);
      node.classList.toggle("done", e.done);
      var spot = e.x + "," + e.y;
      stack[spot] = (stack[spot] || 0) + 1;
      node.style.setProperty("--nth", stack[spot] - 1);
      place(node, e);
    });
    Array.prototype.slice.call(layer.children).forEach(function (node) {
      if (!seen[node.getAttribute("data-key")]) node.remove();
    });
  }

  function renderMessages() {
    var ev = A.view.evening, list = $("message-list");
    if (!changed(list, ev.id + ev.messages.map(function (m) { return m.status; }).join("|"))) return;
    ev.messages.forEach(function (m) {
      var li = el("li", m.done ? "done" : "");
      li.appendChild(el("span", "envelope-key", m.id));
      var body = el("div");
      body.appendChild(el("p", "message-text", "“" + m.text + "”, from " + m.from + " to " + m.to + (m.urgent ? " (by beat " + m.by + ")" : "")));
      body.appendChild(el("p", "note message-status", m.status));
      li.appendChild(body);
      list.appendChild(li);
    });
  }

  function adviceButton(spec, testid, keys, ghost) {
    var b = button(spec.label, function () { A.go({ action: "say", token: spec.token }); }, testid, "advice");
    b.setAttribute("data-token", spec.token);
    if (spec.off) { b.setAttribute("aria-disabled", "true"); b.title = spec.off; }
    else {
      keys.n += 1;
      if (keys.n <= 9) { b.insertBefore(el("kbd", null, String(keys.n)), b.firstChild); b.setAttribute("data-key-number", keys.n); }
    }
    if (ghost.indexOf(spec.token) !== -1) { b.classList.add("suggested"); b.appendChild(el("span", "sr-only", " (suggested)")); }
    return b;
  }

  function renderAdvice() {
    var ev = A.view.evening, box = $("advice"), ghost = ev.hint.lines;
    var sig = JSON.stringify([ev.id, ev.groups, ev.extras, ghost]);
    if (!changed(box, sig)) return;
    var keys = { n: 0 };
    ev.groups.forEach(function (g) {
      var row = el("div", "advice-group");
      row.setAttribute("role", "group");
      row.setAttribute("aria-label", "Lines for message " + g.msg);
      row.appendChild(el("span", "envelope-key", g.msg));
      g.buttons.forEach(function (spec) { row.appendChild(adviceButton(spec, "qp-say-" + spec.token.replace(/[:>]/g, "-"), keys, ghost)); });
      box.appendChild(row);
    });
    if (ev.extras.length) {
      var row = el("div", "advice-group extra");
      row.setAttribute("role", "group");
      row.setAttribute("aria-label", "Other lines");
      ev.extras.forEach(function (spec) { row.appendChild(adviceButton(spec, "qp-say-" + spec.token.replace(/[:>]/g, "-"), keys, ghost)); });
      box.appendChild(row);
    }
    if (ev.over) box.appendChild(el("p", "note", "No more lines tonight. Restore the Evening to play it again."));
  }

  function renderPending() {
    var ev = A.view.evening, list = $("pending-list");
    if (changed(list, JSON.stringify([ev.id, ev.beat, ev.pending]))) {
      ev.pending.forEach(function (line, i) {
        var li = el("li", line.tag ? "warned" : "");
        li.appendChild(el("span", "pending-words", line.words));
        if (line.tag) li.appendChild(el("span", "pending-tag", line.tag));
        var x = button("Take back", function () { A.go({ action: "unsay", index: i }); }, "qp-unsay-" + i);
        x.setAttribute("aria-label", "Take back: " + line.words);
        li.appendChild(x);
        list.appendChild(li);
      });
      if (!ev.pending.length && !ev.over) list.appendChild(el("li", "empty", "No lines yet. Sending an empty beat lets it pass."));
    }
    $("pending-block").hidden = ev.over;
    setText($("preview"), ev.preview);
    $("send-button").hidden = ev.over;
    setText($("send-button"), ev.pending.length ? "Send the beat" : "Let the beat pass");
  }

  function renderOutcome() {
    var view = A.view, ev = view.evening, status = $("status");
    var said = view.message && A.lastAction !== "open" && A.lastAction !== "difficulty" ? view.message : "";
    setText(status, said);
    status.classList.toggle("refused", !view.ok);
    var card = $("result-card"), r = ev.result;
    card.hidden = !r;
    if (r && changed($("result-body"), ev.id + r.grade + r.note + (r.short ? "s" : "") + view.totals.fragments)) {
      var body = $("result-body");
      body.appendChild(el("p", "result-title", (r.grade === "delivered" ? "✓ " : "") + r.title));
      body.appendChild(el("p", null, r.note + (r.short ? " Short-way mark held." : "")));
      if (r.fragment) {
        var frag = el("div", "fragment-inline");
        var icon = el("span", "keepsake-holder");
        icon.innerHTML = r.fragment.icon;
        frag.appendChild(icon);
        var words = el("p");
        words.appendChild(el("strong", null, "Memory fragment: " + r.fragment.title + ". "));
        words.appendChild(el("span", "story-line", r.fragment.text));
        frag.appendChild(words);
        body.appendChild(frag);
      }
    }
    var hist = $("history-list");
    if (changed(hist, ev.id + ev.history.map(function (h) { return h.words; }).join("|"))) {
      ev.history.slice().reverse().forEach(function (h) { hist.appendChild(el("li", null, "Beat " + h.beat + ": " + h.words)); });
      if (!ev.history.length) hist.appendChild(el("li", null, "Nothing has been sent yet."));
    }
    setText($("history-last"), ev.history.length ? "Last beat: " + ev.history[ev.history.length - 1].words : "");
  }

  // ---- the Evening picker ----
  function renderPickers() {
    var view = A.view, ev = view.evening;
    if (A.shownChapter === null || A.shownEvening !== ev.id) A.shownChapter = ev.chapter;
    A.shownEvening = ev.id;
    var tabs = $("chapter-tabs");
    var sig = view.chapters.map(function (c) { return c.kept + "/" + c.delivered; }).join(",") + A.shownChapter;
    if (changed(tabs, sig)) {
      view.chapters.forEach(function (c) {
        var b = button(c.number + ". " + c.name + " (" + c.delivered + "/6 delivered)", function () { A.shownChapter = c.number; renderPickers(); },
          "qp-chapter-" + c.number, "chapter-tab" + (c.number === A.shownChapter ? " on" : ""));
        b.setAttribute("aria-pressed", String(c.number === A.shownChapter));
        tabs.appendChild(b);
      });
    }
    var chapter = view.chapters[A.shownChapter - 1];
    var row = $("evening-row");
    if (changed(row, chapter.number + chapter.evenings.map(function (e) { return e.grade + (e.current ? "*" : ""); }).join(","))) {
      chapter.evenings.forEach(function (e) {
        var b = button(e.number + " " + GRADE_MARK[e.grade], function () { A.go({ action: "evening", id: e.id }); }, "qp-evening-" + e.id,
          "evening-btn" + (e.grade ? " " + e.grade : "") + (e.current ? " on" : ""));
        b.setAttribute("aria-label", "Evening " + e.number + ", " + e.name + (e.grade ? ", " + GRADE_WORDS[e.grade] : "") +
          (e.current ? ", open now" : ""));
        if (e.current) b.setAttribute("aria-current", "true");
        b.title = e.name;
        row.appendChild(b);
      });
    }
    if (A.shownChapter === ev.chapter) setText($("chapter-intro"), ev.intro);
    else setText($("chapter-intro"), chapter.name + ": choose an Evening.");
    var t = view.totals;
    setText($("tally"), t.beats + " beats sent, " + t.backs + " taken back, " + t.restores + " restores.");
  }

  A.shownChapter = null;
  A.shownEvening = null;

  function removeLast() {
    var n = A.view.evening.pending.length;
    if (n) A.go({ action: "unsay", index: n - 1 });
  }

  A.wireBoard = function () {
    $("send-button").addEventListener("click", function () { A.go({ action: "send" }); });
    $("back-button").addEventListener("click", function () { A.go({ action: "back" }); });
    $("restore-button").addEventListener("click", function () { A.go({ action: "restore" }); });
    $("check-button").addEventListener("click", function () { A.go({ action: "check" }); });
    $("next-button").addEventListener("click", function () { A.go({ action: "next" }); });
    $("prev-button").addEventListener("click", function () { A.go({ action: "step", by: -1 }); });
    $("forward-button").addEventListener("click", function () { A.go({ action: "step", by: 1 }); });
    document.addEventListener("keydown", function (e) {
      if (!A.view || e.ctrlKey || e.metaKey || e.altKey) return;
      var t = e.target;
      if (t && t.matches && t.matches("input, textarea, select, [contenteditable]")) return;
      if (document.querySelector("[role='dialog']:not([hidden])")) return;
      var key = e.key.toLowerCase();
      if (/^[1-9]$/.test(key)) {
        var b = document.querySelector('#advice button[data-key-number="' + key + '"]');
        if (b) b.click();
      } else if (key === "s") A.go({ action: "send" });
      else if (key === "x") removeLast();
      else if (key === "b" || key === "backspace") A.go({ action: "back" });
      else if (key === "r") A.go({ action: "restore" });
      else if (key === "c") A.go({ action: "check" });
      else if (key === "h") $("hint-button").click();
      else if (key === "n") A.go({ action: "next" });
      else if (key === "[") A.go({ action: "step", by: -1 });
      else if (key === "]") A.go({ action: "step", by: 1 });
      else return;
      e.preventDefault();
    });
  };
  A.renderers.push(renderWick, renderNet, renderMessages, renderAdvice, renderPending, renderOutcome, renderPickers);
})();
