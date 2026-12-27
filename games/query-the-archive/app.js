/* Query the Archive (loads last): wire() and boot(). Glue only: it starts the Python engine, hands every request to it and keeps the save in step. All
   the rules live in game.py and the modules listed in QueryArchiveApp.ENGINE_MODULES. Saved queries are restored but never run on load. */
(function () {
  "use strict";

  var A = window.QueryArchiveApp;
  var $ = A.$, send = A.send;

  function wire() {
    $("toast").addEventListener("click", function () { A.showToast(""); });
    A.wireDesk();
    A.wirePanels();
    if (A.wireKit) A.wireKit();
    $("reset-button").addEventListener("click", function () {
      A.askThen("query-the-archive-reset", "Start the records over? Your filed slips, drafts and Clause Drawer will be erased. The Archive itself never changes.", "Erase them", function () {
        A.knownEarned = null;
        send({ action: "reset" });
      });
    });
    // The save widget loads a save straight into the engine; this redraws afterwards.
    window.queryArchiveRefresh = function () { if (A.engine) { A.knownEarned = null; send({ action: "open" }); A.persist(); } };   // a loaded save must survive a reload
  }

  function filedCount(text) {
    try { return Object.keys(JSON.parse(text).filed || {}).length; } catch (e) { return 0; }
  }

  // New Game is the only big button for a signed-out player with no save code, and their records live in this browser. So they are never emptied without
  // asking, and a copy is kept even then.
  function offerEmptyRecords(saved, filed) {
    A.askThen("query-the-archive-new-game", "This browser already has " + filed + " filed " + (filed === 1 ? "slip" : "slips") +
      ". Start empty records instead? Cancel keeps them.", "Start empty records", function () {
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
    window.NoyvjDifficulty.mount("#difficulty-slot", { game: "query-the-archive", collapsible: true, descriptions: DIFF_TEXT });
    window.NoyvjDifficulty.onChange(function (d) { if (d.game === "query-the-archive") send({ action: "difficulty", level: d.level }); });
    send({ action: "difficulty", level: window.NoyvjDifficulty.get("query-the-archive") });
  }

  async function boot() {
    var changelog = A.loadChangelog ? A.loadChangelog() : null;
    var pyodide = await window.loadPyodide();
    await pyodide.loadPackage("sqlite3");     // not part of the base download in this Python build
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
    var filed = filedCount(saved);
    if (choice === "new" && !filed) saved = null;
    A.engine = { handle: pyodide.globals.get("handle"), getState: pyodide.globals.get("get_state"), loadState: pyodide.globals.get("load_state") };
    if (saved && saved !== "{}") {
      A.lsSet(A.BACKUP_KEY, saved);      // kept until the next good save, so a load problem can never cost the player a game
      try { A.engine.loadState(pyodide.toPy(JSON.parse(saved))); } catch (e) { /* a bad save never blocks play */ }
    }
    send({ action: "open" });
    wireDifficulty();
    if (choice === "new" && filed) offerEmptyRecords(saved, filed);
    await changelog;
    if (A.initTutorial) A.initTutorial();
  }

  wire();
  boot().catch(function (err) {
    $("engine-status").textContent = "The Archive could not open (" + err + "). Reload to try again.";
  });
})();
