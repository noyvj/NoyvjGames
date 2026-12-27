/* Orbital Postmaster (loads last): wire() and boot(). Glue only: it starts the Python engine and keeps the save in step. All the rules live in game.py and
   the modules listed in OrbitalPostmasterApp.ENGINE_MODULES. */
(function () {
  "use strict";

  var A = window.OrbitalPostmasterApp;
  var $ = A.$, send = A.send;

  function wire() {
    $("toast").addEventListener("click", function () { A.showToast(""); });
    A.wireDesk();
    A.wirePanels();
    $("reset-button").addEventListener("click", function () {
      A.askThen("orbital-postmaster-reset", "Start the whole game over? Every postmark, seal and station will be erased.", "Erase it", function () {
        A.knownEarned = null;
        send({ action: "reset" });
      });
    });
    if (window.NoyvjSfx) $("sfx-slot").appendChild(window.NoyvjSfx.control());
    // The save widget loads a save straight into the engine; this redraws afterwards and keeps this browser's copy in step.
    window.orbitalPostmasterRefresh = function () { if (A.engine) { A.knownEarned = null; A.closeReplay(); send({ action: "open" }); A.persist(); } };   // a loaded save must survive a reload
  }

  function progressCount(text) {
    try {
      var data = JSON.parse(text);
      return Object.keys(data.delivered || {}).length + ((data.night && data.night.count) || 0) + (data.bench ? 1 : 0);
    } catch (e) { return 0; }
  }

  // New Game is the only big button for a signed-out player with no save code, and their archive lives in this browser. So it is never emptied without
  // asking, and a copy is kept even then.
  function offerEmptyGame(saved) {
    A.askThen("orbital-postmaster-new-game", "This browser already has a game with delivered rounds or one on the desk. Start an empty one instead? Cancel keeps it.",
      "Start an empty game", function () {
        A.lsSet(A.BEFORE_NEW_KEY, saved);
        A.knownEarned = null;
        send({ action: "reset" });
      });
  }

  async function boot() {
    var changelog = A.loadChangelog();
    var pyodide = await window.loadPyodide();
    var sources = await Promise.all(A.ENGINE_MODULES.concat("game.py").map(async function (name) {
      return (await fetch(name, { cache: "no-cache" })).text();
    }));
    A.ENGINE_MODULES.forEach(function (name, i) { pyodide.FS.writeFile(name.split("/").pop(), sources[i], { encoding: "utf8" }); });
    await pyodide.runPythonAsync(sources[sources.length - 1]);
    window.pyodide = pyodide;   // the shared save widget looks for it
    $("engine-status").textContent = "";
    // The opening screen (shared/opening-screen.js) answers first. A.engine stays unset until then, so no key press can write over the local save.
    var choice = "continue";
    try { if (window.NoyvjOpeningScreen && window.NoyvjOpeningScreen.choice) choice = await window.NoyvjOpeningScreen.choice; } catch (e) { choice = "continue"; }
    var saved = A.lsGet(A.STORE_KEY);
    var count = progressCount(saved);
    if (choice === "new" && !count) saved = null;
    A.engine = { handle: pyodide.globals.get("handle"), getState: pyodide.globals.get("get_state"), loadState: pyodide.globals.get("load_state") };
    var level = A.lsGet(A.LEVEL_KEY);
    if (level) A.engine.handle(JSON.stringify({ action: "difficulty", level: level }));
    if (saved && saved !== "{}") {
      A.lsSet(A.BACKUP_KEY, saved);      // kept until the next good save, so a load problem can never cost the player a game
      try { A.engine.loadState(pyodide.toPy(JSON.parse(saved))); } catch (e) { /* a bad save never blocks play */ }
    }
    send({ action: "open" });
    if (choice === "new" && count) offerEmptyGame(saved);
    await changelog;
    A.initTutorial();
  }

  wire();
  boot().catch(function (err) {
    $("engine-status").textContent = "The tug could not start (" + err + "). Reload to try again.";
  });
})();
