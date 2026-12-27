/* Material Match (loads last): wire() and boot(). Glue only: it starts the Python engine, hands every request to it and
   keeps the save in step. All the rules live in game.py and the modules listed in MaterialMatchApp.ENGINE_MODULES. */
(function () {
  "use strict";

  var A = window.MaterialMatchApp;
  var $ = A.$, send = A.send;

  function wire() {
    $("toast").addEventListener("click", function () { A.showToast(""); });
    A.wireBrief();
    A.wireShelf();
    A.wireExtras();
    A.wireKit();
    // The save widget loads a save straight into the engine; this redraws afterwards.
    window.materialMatchRefresh = function () { if (A.engine) { A.knownEarned = null; A.resetChapter(); send({ action: "open" }); A.persist(); } };   // a loaded save must survive a reload
  }

  function clearedCount(text) {
    try { return (JSON.parse(text).cleared || []).length; } catch (e) { return 0; }
  }

  // New Game is the only big button for a signed-out player with no save code, and their wall lives in this browser. So it
  // is never emptied without asking, and a copy is kept even then.
  function offerEmptyWorkshop(saved, cleared) {
    A.askThen("material-match-new-game", "This browser already has a workshop with " + cleared + " cleared " + (cleared === 1 ? "brief" : "briefs") +
      ". Start an empty one instead? Cancel keeps it.", "Start an empty workshop", function () {
      A.lsSet(A.BEFORE_NEW_KEY, saved);
      A.knownEarned = null;
      A.resetChapter();
      send({ action: "reset" });
    });
  }

  // ---- difficulty (shared/difficulty.js keeps the choice; the engine is told and only changes the suggestion ladder) ----
  var DIFF_TEXT = {
    easy: "The first suggestion opens the nudge and the hint together.",
    normal: "The game as designed: nudge, then hint, then a pick that works.",
    hard: "Suggestions stop at the hint; there is no answer step."
  };
  function wireDifficulty() {
    if (!window.NoyvjDifficulty) return;
    window.NoyvjDifficulty.mount("#difficulty-slot", { game: "material-match", collapsible: true, descriptions: DIFF_TEXT });
    window.NoyvjDifficulty.onChange(function (d) { if (d.game === "material-match") A.send({ action: "difficulty", level: d.level }); });
    A.send({ action: "difficulty", level: window.NoyvjDifficulty.get("material-match") });
  }

  async function boot() {
    var changelog = A.loadChangelog();
    var pyodide = await window.loadPyodide();
    for (var i = 0; i < A.ENGINE_MODULES.length; i++) {
      var source = await (await fetch(A.ENGINE_MODULES[i], { cache: "no-cache" })).text();
      pyodide.FS.writeFile(A.ENGINE_MODULES[i], source, { encoding: "utf8" });
    }
    await pyodide.runPythonAsync(await (await fetch("game.py", { cache: "no-cache" })).text());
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
    if (choice === "new" && cleared) offerEmptyWorkshop(saved, cleared);
    await changelog;
    A.initTutorial();
  }

  wire();
  boot().catch(function (err) {
    $("engine-status").textContent = "The workshop could not start (" + err + "). Reload to try again.";
  });
})();
