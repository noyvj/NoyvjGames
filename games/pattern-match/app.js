/* Pattern Match (loads last): wire() and boot(). Glue only: it starts the Python engine, hands every request to it and keeps the save in step. All the
   rules live in game.py and the modules listed in PatternMatchApp.ENGINE_MODULES. */
(function () {
  "use strict";

  var A = window.PatternMatchApp;
  var $ = A.$, send = A.send;

  function wire() {
    $("toast").addEventListener("click", function () { A.showToast(""); });
    A.wireReceiver();
    A.wirePanels();
    A.wireKit();
    $("reset-button").addEventListener("click", function () {
      A.askThen("pattern-match-reset", "Start over? Cleared tapes, the Signal Log, the Toolbox and practice tapes will be erased.", "Erase them", function () {
        A.knownEarned = null;
        send({ action: "reset" });
      });
    });
    // The save widget loads a save straight into the engine; this redraws afterwards.
    window.patternMatchRefresh = function () { if (A.engine) { A.knownEarned = null; $("pattern").blur(); send({ action: "open" }); A.persist(); } };   // a loaded save must survive a reload
  }

  function clearedCount(text) {
    try { var data = JSON.parse(text); return Object.keys(data.best || {}).length + Object.keys(data.practice || {}).length; } catch (e) { return 0; }
  }

  // New Game is the only big button for a signed-out player with no save code, and their progress lives in this browser. So it is never emptied without
  // asking, and a copy is kept even then.
  function offerEmptyLog(saved, cleared) {
    A.askThen("pattern-match-new-game", "This browser already has " + cleared + " cleared " + (cleared === 1 ? "tape" : "tapes") +
      ". Start empty instead? Cancel keeps them.", "Start empty", function () {
      A.lsSet(A.BEFORE_NEW_KEY, saved);
      A.knownEarned = null;
      send({ action: "reset" });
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
    window.NoyvjDifficulty.mount("#difficulty-slot", { game: "pattern-match", collapsible: true, descriptions: DIFF_TEXT });
    window.NoyvjDifficulty.onChange(function (d) { if (d.game === "pattern-match") A.go({ action: "difficulty", level: d.level }); });
    A.go({ action: "difficulty", level: window.NoyvjDifficulty.get("pattern-match") });
  }

  async function source(url) {
    var response = await fetch(url, { cache: "no-cache" });
    if (!response.ok) throw new Error(url + " did not load");
    return response.text();
  }

  async function boot() {
    var changelog = A.loadChangelog();
    var pyodide = await window.loadPyodide();
    var modules = A.SHARED_MODULES.map(function (n) { return [n, "../../shared/" + n]; })
      .concat(A.ENGINE_MODULES.map(function (n) { return [n, n]; }));
    var sources = await Promise.all(modules.map(function (m) { return source(m[1]); }));
    modules.forEach(function (m, i) { pyodide.FS.writeFile(m[0], sources[i], { encoding: "utf8" }); });
    await pyodide.runPythonAsync(await source("game.py"));
    window.pyodide = pyodide;   // the shared save widget looks for it
    $("engine-status").textContent = "";
    // The opening screen (shared/opening-screen.js) answers first. A.engine stays unset until then, so no key press can write over the local save.
    var choice = "continue";
    try { if (window.NoyvjOpeningScreen && window.NoyvjOpeningScreen.choice) choice = await window.NoyvjOpeningScreen.choice; } catch (e) { choice = "continue"; }
    var saved = A.lsGet(A.STORE_KEY);
    var cleared = clearedCount(saved);
    if (choice === "new" && !cleared) saved = null;
    A.engine = { handle: pyodide.globals.get("handle"), getState: pyodide.globals.get("get_state"), loadState: pyodide.globals.get("load_state") };
    if (saved && saved !== "{}") {
      A.lsSet(A.BACKUP_KEY, saved);      // kept until the next good save, so a load problem can never cost the player a game
      try { A.engine.loadState(pyodide.toPy(JSON.parse(saved))); } catch (e) { /* a bad save never blocks play */ }
    }
    send({ action: "open" });
    wireDifficulty();
    if (choice === "new" && cleared) offerEmptyLog(saved, cleared);
    await changelog;
    A.initTutorial();
  }

  wire();
  boot().catch(function (err) {
    $("engine-status").textContent = "The receiver could not start (" + err + "). Reload to try again.";
  });
})();
