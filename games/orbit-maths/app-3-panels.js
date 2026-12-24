/* Orbit Maths, part 3: the three goals, the hint ladder, the Notebook, the tally numbers and the difficulty choice. Glue only. */
(function () {
  "use strict";

  var A = window.OrbitMathsApp;
  var $ = A.$, el = A.el, changed = A.changed, setText = A.setText;

  function renderGoals() {
    var list = $("goals-list");
    if (!changed(list, "g" + A.view.goals.map(function (g) { return g.id + g.have; }).join(","))) return;
    if (!A.view.goals.length) { list.appendChild(el("li", null, "Every achievement is earned. Heron thanks you.")); return; }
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
    setText(btn, h.rung === 0 ? "Would you like a suggestion?" : (h.rung === 1 ? "Another hint" : "Another hint: the answer"));
    $("hint-box").hidden = !h.shown;
    $("hint-limit").hidden = !(h.shown && h.max < 3 && h.rung >= h.max);
    $("hint-nudge").hidden = !h.nudge;
    setText($("hint-nudge"), h.nudge ? "Nudge: " + h.nudge : "");
    $("hint-hint").hidden = !h.hint;
    setText($("hint-hint"), h.hint ? "Hint: " + h.hint : "");
    $("hint-answer").hidden = !h.answer.length;
    var method = $("hint-method");
    if (changed(method, A.view.sheet.id + h.answer.length)) h.answer.forEach(function (t) { method.appendChild(el("li", null, t)); });
  }

  function renderNotebook() {
    var list = $("notebook-list");
    setText($("notebook-summary"), A.view.pages + " of " + A.view.notebook.length + " pages filled.");
    A.bumpStat("stat-pages", A.view.pages);
    A.bumpStat("stat-hints", A.view.hints_used);
    if (!changed(list, A.view.notebook.map(function (p) { return p.filled ? "1" : "0"; }).join(""))) return;
    A.view.notebook.forEach(function (page) {
      var li = el("li", "card" + (page.filled ? " filled" : ""));
      li.setAttribute("data-page", page.id);
      li.appendChild(el("p", "card-name", (page.filled ? "\u2713 " : "") + page.title));
      if (page.filled) page.lines.forEach(function (t) { li.appendChild(el("p", "card-how", t)); });
      else li.appendChild(el("p", "note card-empty", "Not filled yet. Used in: " + page.where + "."));
      list.appendChild(li);
    });
  }

  // ---- difficulty (shared/difficulty.js): the page keeps the choice, the engine applies it and is never told to save it ----
  var DIFF_GAME = "orbit-maths";
  var DIFF_TEXT = {
    easy: "The first hint press opens the nudge and the hint together.",
    normal: "The game as designed: a nudge, then a hint, then the answer.",
    hard: "No answer step: the nudge and the hint are all the help there is. Items and records are the same on all three; nothing is locked."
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
    A.wirePanelToggle("notebook-toggle-button", "notebook-panel");
    $("hint-button").addEventListener("click", function () {
      var btn = $("hint-button");
      A.send({ action: "hint" });
      if (btn.hidden) $("hint-box").focus();
    });
    $("hint-fill").addEventListener("click", function () {
      var h = A.view.hint;
      if (h.option !== null) {
        var pick = $("pick-box").querySelector('[data-option="' + h.option + '"]');
        if (pick) pick.focus();
        A.setFeedback("The answer is highlighted: press it to tick the item.", "");
        return;
      }
      $("answer-input").value = h.fill;
      $("check-button").focus();
      A.setFeedback("Filled in. Press Check it to tick the item.", "");
    });
  };
  A.renderers.push(renderGoals, renderHints, renderNotebook);
})();
