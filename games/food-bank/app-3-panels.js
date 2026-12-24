/* Food Bank, part 3: the stats, the three goals, what the households say, the suggestion ladder, the Pantry Wall, the Neighbours Book and the
   difficulty. Glue only. */
(function () {
  "use strict";

  var A = window.FoodBankApp;
  var $ = A.$, el = A.el, changed = A.changed, setText = A.setText;

  function renderStats() {
    var t = A.view.totals;
    setText($("stat-covered"), t.covered + "/" + t.total);
    setText($("stat-full"), String(t.full));
    setText($("stat-families"), t.families + "/" + t.households);
    setText($("stat-meals"), String(t.meals));
    setText($("tally-line"), "Things packed and boxes booked so far: " + t.tally + ".");
  }

  function renderGoals() {
    var list = $("goals-list");
    if (!changed(list, "g" + A.view.goals.map(function (g) { return g.id + g.have; }).join(","))) return;
    if (!A.view.goals.length) { list.appendChild(el("li", null, "Every goal is done. Larch Street is well fed.")); return; }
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

  function renderReview() {
    var lines = A.view.review;
    $("review-box").hidden = !lines.length;
    var list = $("review-list");
    if (!changed(list, "r" + A.view.week.id + lines.map(function (r) { return r.line; }).join("|"))) return;
    lines.forEach(function (r) {
      var li = el("li", "review l" + r.level);
      li.appendChild(el("strong", null, r.name + ": "));
      li.appendChild(document.createTextNode("“" + r.line + "”"));
      list.appendChild(li);
    });
  }

  function renderHints() {
    var h = A.view.hint;
    var btn = $("hint-button");
    btn.hidden = h.rung >= h.limit;
    setText(btn, h.rung === 0 ? "Would you like a suggestion?" : (h.rung === 1 ? "A hint: one box" : "Show a whole answer"));
    $("hint-nudge").hidden = !h.nudge;
    setText($("hint-nudge"), h.nudge ? "Nudge: " + h.nudge : "");
    $("hint-hint").hidden = !h.hint;
    setText($("hint-hint"), h.hint ? "Hint: " + h.hint : "");
    $("hint-answer").hidden = !h.answer.length;
    setText($("hint-money"), h.money);
    var steps = $("hint-steps");
    if (changed(steps, "s" + h.answer.join("|"))) h.answer.forEach(function (s) { steps.appendChild(el("li", null, s)); });
    $("use-button").hidden = !h.answer.length;
    $("again-button").hidden = h.rung === 0;
  }

  function renderWall() {
    var t = A.view.totals;
    setText($("wall-summary"), t.covered + " of " + t.total + " weeks covered · " + t.full + " Full weeks");
    setText($("wall-toggle-button"), "Pantry Wall (" + t.covered + ")");
    var holder = $("wall-holder");
    if (holder.dataset.sig !== A.view.wall) { holder.dataset.sig = A.view.wall; holder.innerHTML = A.view.wall; }     // drawn by render.py
    var list = $("wall-list");
    var sig = A.view.seasons.map(function (c) { return c.open + c.weeks.map(function (w) { return w.stamp; }).join(""); }).join("|");
    if (!changed(list, "a" + sig)) return;
    A.view.seasons.forEach(function (season) {
      list.appendChild(el("h3", null, season.name + " (" + season.done + "/" + season.total + ")"));
      if (!season.open) list.appendChild(el("p", "note", season.lock));
      var grid = el("div", "wall-grid");
      season.weeks.forEach(function (week) {
        var b = A.button("", "wall-tile s" + week.stamp);
        b.setAttribute("data-open-week", week.id);
        b.disabled = !season.open;
        b.appendChild(el("span", "tile-name", week.name));
        b.appendChild(el("span", "tile-stamp", season.open ? week.stamp_name : "Locked"));
        grid.appendChild(b);
      });
      list.appendChild(grid);
    });
  }

  function renderBook() {
    var holder = $("book-entries");
    var t = A.view.totals;
    setText($("book-summary"), t.people + " of " + t.people_total + " people in the book.");
    setText($("book-toggle-button"), "Neighbours Book (" + t.people + ")");
    if (!changed(holder, "b" + A.view.book.map(function (e) { return e.met ? e.notes.length + "x" + e.times : "-"; }).join("|"))) return;
    var waiting = A.view.book.filter(function (e) { return !e.met; }).length;
    if (waiting) holder.appendChild(el("p", "note", waiting + (waiting === 1 ? " person" : " people") + " still to meet."));
    A.view.book.forEach(function (entry) {
      if (!entry.met) return;
      var row = el("article", "book-entry met");
      row.appendChild(el("p", "book-name", entry.name));
      row.appendChild(el("p", "note", entry.about + " · " + entry.times + (entry.kind === "volunteer" ? " shift" : " box week") + (entry.times === 1 ? "" : "s")));
      entry.notes.forEach(function (n) { row.appendChild(el("p", "book-note", n)); });
      if (entry.more) row.appendChild(el("p", "note", "There is more to learn."));
      holder.appendChild(row);
    });
  }

  A.wirePanels = function () {
    $("hint-button").addEventListener("click", function () {
      A.send({ action: "hint" });
      if ($("hint-button").hidden && document.activeElement === document.body) $("hint-box").focus();
    });
    $("use-button").addEventListener("click", function () { A.sendStamped({ action: "use" }); });
    $("again-button").addEventListener("click", function () { A.send({ action: "again" }); $("hint-button").focus(); });
    A.wirePanelToggle("wall-toggle-button", "wall-panel");
    A.wirePanelToggle("book-toggle-button", "book-panel");
    $("wall-list").addEventListener("click", function (e) {
      var b = e.target.closest("[data-open-week]");
      if (!b) return;
      A.send({ action: "week", id: b.getAttribute("data-open-week") });
      A.toPanel("week-panel");
    });
  };

  // ---- difficulty (shared/difficulty.js keeps the choice; the engine is told and only changes how the suggestions open) ----
  var DIFF_TEXT = {
    easy: "A suggestion opens with the nudge and one box at once.",
    normal: "The game as designed: nudge, one box, then a whole answer.",
    hard: "Suggestions stop at the one box; there is no answer step."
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

  A.renderers.push(renderStats, renderGoals, renderReview, renderHints, renderWall, renderBook);
})();
