/* Repair the Ship's Code (loads last): wire() and boot(). Glue only: it starts the Python engine, hands every request to it and keeps the save in step.
   All the rules live in game.py and the modules listed in ShipCodeApp.ENGINE_MODULES. */
(function () {
  "use strict";

  var A = window.ShipCodeApp;
  var $ = A.$, send = A.send;

  function wire() {
    $("toast").addEventListener("click", function () { A.showToast(""); });
    A.wireShip();
    A.wireBench();
    if (A.wirePanels) A.wirePanels();
    if (A.wireKit) A.wireKit();
    $("restart-button").addEventListener("click", function () {
      A.askThen("repair-the-ships-code-restart", "Start the voyage over? Your repairs, code and tally will be erased.", "Erase it", function () {
        A.knownEarned = null;
        send({ action: "restart" });
      });
    });
    // The save widget loads a save straight into the engine; this redraws afterwards.
    window.shipCodeRefresh = function () { if (A.engine) { A.knownEarned = null; send({ action: "open" }); A.persist(); } };   // a loaded save must survive a reload
  }

  function fixedCount(text) {
    try { return (JSON.parse(text).fixed || []).length; } catch (e) { return 0; }
  }

  // New Game is the only big button for a signed-out player with no save code, and their repairs live in this browser. So they are never wiped without
  // asking, and a copy is kept even then.
  function offerFreshShip(saved, fixed) {
    A.askThen("repair-the-ships-code-new-game", "This browser already has a voyage with " + fixed + " repaired " + (fixed === 1 ? "system" : "systems") +
      ". Start a fresh ship instead? Cancel keeps it.", "Start a fresh ship", function () {
      A.lsSet(A.BEFORE_NEW_KEY, saved);
      A.knownEarned = null;
      send({ action: "restart" });
    });
  }

  // ---- difficulty (shared/difficulty.js keeps the choice; the engine is told and only changes the suggestion ladder) ----
  var DIFF_TEXT = {
    easy: "The first suggestion opens the nudge and the hint together.",
    normal: "The game as designed: nudge, then hint, then the answer.",
    hard: "Suggestions stop at the hint; there is no answer step."
  };
  function wireDifficulty() {
    if (!window.NoyvjDifficulty) return;
    window.NoyvjDifficulty.mount("#difficulty-slot", { game: "repair-the-ships-code", collapsible: true, descriptions: DIFF_TEXT });
    window.NoyvjDifficulty.onChange(function (d) { if (d.game === "repair-the-ships-code") send({ action: "difficulty", level: d.level }); });
    send({ action: "difficulty", level: window.NoyvjDifficulty.get("repair-the-ships-code") });
  }

  async function boot() {
    var changelog = A.loadChangelog ? A.loadChangelog() : null;
    var pyodide = await window.loadPyodide();
    var sources = await Promise.all(A.ENGINE_MODULES.concat("game.py").map(async function (name) {
      var response = await fetch(name, { cache: "no-cache" });
      if (!response.ok) throw new Error(name + " did not load");
      return response.text();
    }));
    A.ENGINE_MODULES.forEach(function (name, i) { pyodide.FS.writeFile(name, sources[i], { encoding: "utf8" }); });
    await pyodide.runPythonAsync(sources[sources.length - 1]);
    window.pyodide = pyodide;   // the shared save widget looks for it
    $("engine-status").textContent = "";
    // The opening screen (shared/opening-screen.js) answers first. A.engine stays unset until then, so no key press can write over the local save.
    var choice = "continue";
    try { if (window.NoyvjOpeningScreen && window.NoyvjOpeningScreen.choice) choice = await window.NoyvjOpeningScreen.choice; } catch (e) { choice = "continue"; }
    var saved = A.lsGet(A.STORE_KEY);
    var fixed = fixedCount(saved);
    if (choice === "new" && !fixed) saved = null;
    A.engine = { handle: pyodide.globals.get("handle"), getState: pyodide.globals.get("get_state"), loadState: pyodide.globals.get("load_state") };
    if (saved && saved !== "{}") {
      A.lsSet(A.BACKUP_KEY, saved);      // kept until the next good save, so a load problem can never cost the player a game
      try { A.engine.loadState(pyodide.toPy(JSON.parse(saved))); } catch (e) { /* a bad save never blocks play */ }
    }
    send({ action: "open" });
    wireDifficulty();
    if (choice === "new" && fixed) offerFreshShip(saved, fixed);
    await changelog;
    if (A.initTutorial) A.initTutorial();
  }

  wire();
  boot().catch(function (err) {
    $("engine-status").textContent = "The ship's computer could not start (" + err + "). Reload to try again.";
  });
})();
