/* Radio Decode, part 4: the Logbook (the map of every station and the entries, each with its raw signal), the Toolkit shelf, the three goals, the hint
   ladder, the tally and the difficulty choice. Glue only. */
(function () {
  "use strict";

  var A = window.RadioDecodeApp;
  var $ = A.$, el = A.el, changed = A.changed;

  function renderMap() {
    var holder = $("band-map");
    var sig = A.view.logbook.map(function (b) { return b.open + b.ids.map(function (s) { return s.filed ? "1" : "0"; }).join(""); }).join();
    if (!changed(holder, sig)) return;
    A.view.logbook.forEach(function (band) {
      var row = el("div", "map-row");
      row.appendChild(el("span", "map-name", band.name + (band.open ? "" : " (shut)")));
      var lights = el("span", "map-lights");
      band.ids.forEach(function (s) {
        var btn = el("button", "light" + (s.filed ? " lit" : ""), s.filed ? "✓" : String(s.number));
        btn.type = "button";
        btn.setAttribute("data-id", s.id);
        btn.setAttribute("aria-label", band.name + " station " + s.number + (s.filed ? ", decoded" : ", not decoded yet"));
        if (!band.open) btn.setAttribute("aria-disabled", "true");
        lights.appendChild(btn);
      });
      row.appendChild(lights);
      holder.appendChild(row);
    });
  }

  function renderEntries() {
    var holder = $("logbook-entries");
    var t = A.view.totals;
    A.setText($("logbook-summary"), t.decoded + " of " + t.total + " messages decoded.");
    var sig = A.view.logbook.map(function (b) { return b.entries.map(function (e) { return e.id; }).join(); }).join(";");
    if (!changed(holder, sig)) return;
    A.view.logbook.forEach(function (band) {
      if (!band.entries.length) return;
      var section = el("section", "log-band");
      section.appendChild(el("h3", null, band.name + " (" + band.entries.length + "/" + band.total + ")"));
      band.entries.forEach(function (entry) {
        var row = el("article", "log-entry");
        row.setAttribute("data-entry", entry.id);
        row.appendChild(el("p", "log-title", entry.number + ". " + entry.title));
        row.appendChild(el("p", "log-plain", entry.plain));
        row.appendChild(el("p", "note story-text", entry.after));
        var raw = el("details", "log-raw");
        raw.appendChild(el("summary", null, "Raw signal (" + entry.how + ")"));
        raw.appendChild(el("p", "signal small", entry.signal));
        row.appendChild(raw);
        section.appendChild(row);
      });
      holder.appendChild(section);
    });
  }

  function renderToolkit() {
    var holder = $("toolkit-list");
    var t = A.view.totals;
    A.setText($("toolkit-summary"), t.decoders + " of " + t.decoders_total + " cards filled in.");
    if (!changed(holder, A.view.toolkit.map(function (c) { return c.filled ? "1" : "0"; }).join(""))) return;
    A.view.toolkit.forEach(function (card) {
      var li = el("li", "card" + (card.filled ? " filled" : ""));
      li.setAttribute("data-card", card.id);
      li.appendChild(el("p", "card-name", (card.filled ? "✓ " : "") + card.name));
      li.appendChild(el("p", "note", card.line));
      if (card.filled) {
        li.appendChild(el("p", "card-how", card.how));
        li.appendChild(el("p", "card-example", "Example: " + card.example));
      } else {
        li.appendChild(el("p", "note card-empty", "Not filled in yet: file one message with it."));
      }
      holder.appendChild(li);
    });
  }

  function renderGoals() {
    var list = $("goals-list");
    if (!changed(list, "g" + A.view.goals.map(function (g) { return g.id + g.have; }).join(","))) return;
    if (!A.view.goals.length) { list.appendChild(el("li", null, "Every goal is done. Every message is in the Logbook.")); return; }
    A.view.goals.forEach(function (g) {
      var li = el("li");
      li.appendChild(el("strong", null, g.label + ": "));
      li.appendChild(document.createTextNode(g.description + " "));
      var bar = el("span", "bar");
      bar.setAttribute("aria-hidden", "true");
      var fill = el("span", "bar-fill");
      fill.style.width = Math.round(100 * g.have / g.need) + "%";
      bar.appendChild(fill);
      li.appendChild(bar);
      li.appendChild(el("span", "goal-count", " " + g.have + "/" + g.need));
      list.appendChild(li);
    });
  }

  function renderHints() {
    var h = A.view.hint;
    var btn = $("hint-button");
    btn.hidden = !h.can_ask;
    A.setText(btn, h.rung === 0 ? "Would you like a suggestion?" : (h.rung === 1 ? "Another hint" : "Another hint: the answer"));
    $("hint-none").hidden = h.shown;
    $("hint-limit").hidden = !(h.shown && h.max < 3 && h.rung >= h.max);
    [["hint-nudge", "Nudge: ", h.nudge], ["hint-hint", "Hint: ", h.hint], ["hint-answer", "Answer: ", h.answer]].forEach(function (row) {
      $(row[0]).hidden = !row[2];
      A.setText($(row[0]), row[2] ? row[1] + row[2] : "");
    });
    A.bumpStat("stat-turns", A.view.tally.turns);
    A.bumpStat("stat-attempts", A.view.tally.attempts);
  }

  // ---- difficulty (shared/difficulty.js): the page keeps the choice, the engine applies it and is never told to save it ----
  var DIFF_GAME = "radio-decode";
  var DIFF_TEXT = {
    easy: "The first hint press opens the nudge and the hint together.",
    normal: "The game as designed: a nudge, then a hint, then the answer.",
    hard: "No answer step: the nudge and the hint are all the help there is. Messages and records are the same on all three; nothing is locked."
  };
  A.sendDifficulty = function () {
    if (!A.engine) return null;
    if (!window.NoyvjDifficulty) return A.send({ action: "open" });
    return A.send({ action: "difficulty", level: window.NoyvjDifficulty.get(DIFF_GAME) });
  };
  function wireDifficulty() {
    if (!window.NoyvjDifficulty) return;
    window.NoyvjDifficulty.mount("#difficulty-slot", { game: DIFF_GAME, collapsible: true, descriptions: DIFF_TEXT });
    window.NoyvjDifficulty.onChange(function (d) { if (d.game === DIFF_GAME) A.sendDifficulty(); });
  }

  A.wirePanels = function () {
    wireDifficulty();
    $("hint-button").addEventListener("click", function () {
      var btn = $("hint-button");
      A.send({ action: "hint" });
      if (btn.hidden && document.activeElement === document.body) $("hint-box").focus();
    });
    A.wirePanelToggle("logbook-toggle-button", "logbook-panel");
    A.wirePanelToggle("toolkit-toggle-button", "toolkit-panel");
    $("band-map").addEventListener("click", function (e) {
      A.onStation(e);
      if (window.NOYVJ_LAYOUT !== "pc" && e.target.closest("[data-id]")) $("receiver-panel").scrollIntoView({ block: "start" });
    });
  };
  A.renderers.push(renderMap, renderEntries, renderToolkit, renderGoals, renderHints);
})();
