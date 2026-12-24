// FY-53: mounts the three-goals list (shared/goals-panel.js); the queue comes from game.py's goals_json().
// AN-17: the difficulty choice (shared/difficulty.js) is page only. The simulation, the save and every achievement are the same on all three
// levels: Easy adds the suggested opening under the goals; Hard shows one goal at a time (style-2-panels.css then also hides the build
// planner's suggestion button and the Codex's "Show a hint" buttons).
(function () {
  if (!window.NoyvjGoals) return;
  var DIFF_TEXT = {
    easy: "Three goals, plus a suggested opening written out under them.",
    normal: "The game as designed: three goals at a time.",
    hard: "One goal at a time, no suggested opening and no clue hint buttons."
  };
  // The same steps as BUILD_PLAN_SUGGESTED in sol_rules.py (a test keeps them equal).
  var OPENING = ["Mine 10 Iron by hand", "Buy the first Auto-Miner", "Build a Recycler before ecology drops", "Fund Near Bodies research",
    "Travel to Mars and start a second economy", "Open a trade route to lift a struggling world", "Fund Far Bodies research"];
  var host = document.querySelector("#goals");
  var panel = null;
  var unbind = null;
  var tip = null;

  function level() { return window.NoyvjDifficulty ? window.NoyvjDifficulty.get("sol") : "normal"; }

  function goals() {
    try {
      var fn = window.pyodide && window.pyodide.globals.get("goals_json");
      if (!fn) return [];
      var text = fn();
      if (fn.destroy) fn.destroy();
      return JSON.parse(text);
    } catch (e) { return []; }
  }

  function mountGoals() {
    var now = level();
    if (panel) { if (unbind) unbind(); panel.destroy(); }
    document.documentElement.setAttribute("data-sol-difficulty", now);
    panel = NoyvjGoals.mount("#goals", { game: "sol", maxVisible: now === "hard" ? 1 : 3, getGoals: goals });
    window.SOL_GOALS = panel;
    unbind = NoyvjGoals.bindCheckbox(panel, "#goals-checkbox");
    if (tip) tip.remove();
    tip = null;
    if (now === "easy" && host) {
      tip = document.createElement("p");
      tip.id = "sol-opening-tip";
      tip.textContent = "Suggested opening: " + OPENING.join(", then ") + ".";
      host.appendChild(tip);
    }
  }

  mountGoals();
  if (window.NoyvjDifficulty) {
    window.NoyvjDifficulty.mount("#difficulty-slot", { game: "sol", collapsible: true, descriptions: DIFF_TEXT });
    window.NoyvjDifficulty.onChange(function (d) { if (d.game === "sol") mountGoals(); });
  }
})();
