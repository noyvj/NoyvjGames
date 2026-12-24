/* Housing Board, part 3: the board's voices, the stats, goals, the suggestion ladder, the Case Book and the difficulty choice. Glue only. */
(function () {
  "use strict";

  var A = window.HousingBoardApp;
  var $ = A.$, el = A.el, changed = A.changed, setText = A.setText;
  var openRules = {};

  function renderStats() {
    var t = A.view.totals;
    setText($("stat-settled"), t.settled + "/" + t.total);
    setText($("stat-good"), String(t.good));
    setText($("stat-common"), String(t.common));
    setText($("stat-met"), t.met + "/" + t.people);
    setText($("tally-line"), "Placements so far: " + t.tally + ". Rounds emptied: " + t.resets + ".");
  }

  function renderGoals() {
    var list = $("goals-list");
    if (!changed(list, "g" + A.view.goals.map(function (g) { return g.id + g.have + g.need; }).join(","))) return;
    A.view.goals.forEach(function (g) {
      var li = el("li");
      li.appendChild(el("strong", null, g.label + ": "));
      li.appendChild(document.createTextNode(g.done ? "Done. " : g.description + " "));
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

  function renderVoices() {
    var list = $("voices-list");
    var round = A.view.round;
    var heard = round.voices.filter(function (v) { return v.heard; }).length;
    setText($("hearing-line"), round.placed ? "" : "Rules read before anyone was placed: " + heard + " of " + round.voices.length + ".");
    $("hearing-line").hidden = Boolean(round.placed);
    var sig = round.id + round.voices.map(function (v) { return v.level + v.reason + v.heard; }).join("|");
    var focused = document.activeElement && document.activeElement.getAttribute && document.activeElement.getAttribute("data-rule");
    if (!changed(list, sig)) return;
    round.voices.forEach(function (voice) {
      var li = el("li", "voice l" + voice.level);
      li.setAttribute("data-voice", voice.id);
      var head = el("p", "voice-head");
      head.appendChild(el("strong", null, voice.name));
      head.appendChild(el("span", "verdict", voice.mark + " " + voice.word));
      li.appendChild(head);
      li.appendChild(el("p", "voice-reason", voice.reason));
      var rule = el("details", "rule");
      rule.open = Boolean(openRules[voice.id]);
      var summary = el("summary", null, "Their rule");
      summary.setAttribute("data-rule", voice.id);
      rule.appendChild(summary);
      rule.appendChild(el("p", "note", voice.who));
      rule.appendChild(el("p", "note", voice.rule));
      li.appendChild(rule);
      list.appendChild(li);
    });
    if (focused && list.querySelector('[data-rule="' + focused + '"]')) list.querySelector('[data-rule="' + focused + '"]').focus({ preventScroll: true });
  }

  function renderHints() {
    var h = A.view.hint;
    var btn = $("hint-button");
    btn.hidden = h.rung >= h.limit;
    setText(btn, h.rung === 0 ? "Would you like a suggestion?" : (h.rung === 1 ? "A hint: one placement" : "Show a whole plan"));
    $("hint-nudge").hidden = !h.nudge;
    setText($("hint-nudge"), h.nudge ? "Nudge: " + h.nudge : "");
    $("hint-hint").hidden = !h.hint;
    setText($("hint-hint"), h.hint ? "Hint: " + h.hint : "");
    $("hint-answer").hidden = !h.answer.length;
    setText($("hint-reaches"), h.reaches);
    var steps = $("hint-steps");
    if (changed(steps, "s" + h.answer.join("|"))) h.answer.forEach(function (s) { steps.appendChild(el("li", null, s)); });
    $("use-button").hidden = !h.answer.length;
    $("again-button").hidden = h.rung === 0;
  }

  function note(row, lines) { lines.forEach(function (line) { row.appendChild(el("p", "book-note", line)); }); }

  function renderCaseBook() {
    var t = A.view.totals, book = A.view.casebook;
    setText($("casebook-summary"), t.settled + " of " + t.total + " rounds settled · " + t.good + " Good Fit · " + t.common + " Common Ground · " +
      t.met + " of " + t.people + " households");
    setText($("casebook-toggle-button"), "Case Book (" + t.settled + ")");
    var town = $("town-holder");
    if (town.dataset.sig !== book.town) { town.dataset.sig = book.town; town.innerHTML = book.town; }     // drawn by art.py
    var rounds = $("casebook-rounds");
    var sig = A.view.chapters.map(function (c) { return c.open + c.rounds.map(function (r) { return r.stamp; }).join(""); }).join("|");
    if (changed(rounds, "r" + sig)) {
      A.view.chapters.forEach(function (chapter) {
        rounds.appendChild(el("h4", null, chapter.name + " (" + chapter.done + "/" + chapter.total + ")"));
        if (!chapter.open) rounds.appendChild(el("p", "note", chapter.lock));
        var grid = el("div", "file-grid");
        chapter.rounds.forEach(function (r) {
          var b = A.button("", "file-tile s" + r.stamp);
          b.setAttribute("data-open-round", r.id);
          b.disabled = !chapter.open;
          b.appendChild(el("span", "tile-name", r.name));
          b.appendChild(el("span", "tile-stamp", chapter.open ? r.mark + " " + r.stamp_name : "Locked"));
          grid.appendChild(b);
        });
        rounds.appendChild(grid);
      });
    }
    var homes = $("casebook-households");
    if (changed(homes, "h" + book.households.map(function (h) { return h.notes.length + "" + h.met; }).join(""))) {
      book.households.forEach(function (h) {
        var row = el("article", "book-entry" + (h.met ? " met" : ""));
        if (h.met) {
          var art = el("div", "hb-art");
          art.innerHTML = h.svg;
          row.appendChild(art);
          row.appendChild(el("p", "book-name", h.name));
          row.appendChild(el("p", "note", h.who));
          note(row, h.notes);
        } else {
          row.appendChild(el("p", "note", "A household not yet housed."));
        }
        homes.appendChild(row);
      });
    }
    var board = $("casebook-board");
    if (changed(board, "b" + book.board.map(function (m) { return m.rounds; }).join(","))) {
      book.board.forEach(function (m) {
        var row = el("article", "book-entry" + (m.rounds ? " met" : ""));
        row.appendChild(el("p", "book-name", m.name));
        row.appendChild(el("p", "note", m.who + " Pleased in " + m.rounds + (m.rounds === 1 ? " round." : " rounds.")));
        note(row, m.notes);
        board.appendChild(row);
      });
    }
  }

  A.wirePanels = function () {
    $("hint-button").addEventListener("click", function () {
      A.send({ action: "hint" });
      if ($("hint-button").hidden && document.activeElement === document.body) $("hint-box").focus();
    });
    $("use-button").addEventListener("click", function () { A.send({ action: "use" }); A.sound("correct"); });
    $("again-button").addEventListener("click", function () { A.send({ action: "again" }); $("hint-button").focus(); });
    // Opening a voice's rule counts as hearing them out; it is opened here so the redraw keeps it open.
    $("voices-list").addEventListener("click", function (e) {
      var summary = e.target.closest("[data-rule]");
      if (!summary) return;
      e.preventDefault();
      var id = summary.getAttribute("data-rule");
      openRules[id] = !openRules[id];
      summary.parentNode.open = openRules[id];
      if (openRules[id]) A.send({ action: "hear", voice: id });
    });
    A.wirePanelToggle("casebook-toggle-button", "casebook-panel");
    $("casebook-rounds").addEventListener("click", function (e) {
      var b = e.target.closest("[data-open-round]");
      if (!b) return;
      A.send({ action: "round", id: b.getAttribute("data-open-round") });
      A.toTable();
    });
  };

  // ---- difficulty (shared/difficulty.js keeps the choice; the engine is told and only changes how the suggestions open) ----
  var DIFF_TEXT = {
    easy: "A suggestion opens with the nudge and one placement at once.",
    normal: "The game as designed: nudge, one placement, then a whole plan.",
    hard: "Suggestions stop at the one placement; there is no answer step."
  };
  A.sendDifficulty = function () {
    if (!window.NoyvjDifficulty) return A.send({ action: "open" });
    return A.send({ action: "difficulty", level: window.NoyvjDifficulty.get(A.DIFF_GAME) });
  };
  A.wireDifficulty = function () {
    if (!window.NoyvjDifficulty) return;
    window.NoyvjDifficulty.mount("#difficulty-slot", { game: A.DIFF_GAME, collapsible: true, descriptions: DIFF_TEXT });
    window.NoyvjDifficulty.onChange(function (d) { if (d.game === A.DIFF_GAME) A.sendDifficulty(); });
  };

  A.renderers.push(renderStats, renderGoals, renderVoices, renderHints, renderCaseBook);
})();
