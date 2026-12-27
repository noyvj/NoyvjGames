/* Saboteur Puzzle (loads last): wire() and boot(). Glue only: it starts the Python engine, hands every request to it and keeps the save in step. All the
   rules live in game.py and the modules listed in SaboteurPuzzleApp.ENGINE_MODULES. */
(function () {
  "use strict";

  var A = window.SaboteurPuzzleApp;
  var $ = A.$, send = A.send;

  function wire() {
    $("toast").addEventListener("click", function () { A.showToast(""); });
    A.wireDesk();
    A.wirePanels();
    A.wireKit();
    $("reset-button").addEventListener("click", function () {
      A.askThen("saboteur-puzzle-reset", "Start over? Closed cases, crew files, the Pallas Log and Endless cases will be erased.", "Erase them", function () {
        A.knownEarned = null;
        send({ action: "reset" });
      });
    });
    // The save widget loads a save straight into the engine; this redraws afterwards.
    window.saboteurPuzzleRefresh = function () { if (A.engine) { A.knownEarned = null; send({ action: "open" }); A.persist(); } };   // a loaded save must survive a reload
    if (window.NoyvjDifficulty) window.NoyvjDifficulty.onChange(function () { if (A.engine) send({ action: "open" }); });
  }

  function clearedCount(text) {
    try { var data = JSON.parse(text); return Object.keys(data.best || {}).length + Object.keys(data.endless || {}).length; } catch (e) { return 0; }
  }

  // New Game is the only big button for a signed-out player with no save code, and their progress lives in this browser. So it is never emptied without
  // asking, and a copy is kept even then.
  function offerEmptyLog(saved, cleared) {
    A.askThen("saboteur-puzzle-new-game", "This browser already has " + cleared + " closed " + (cleared === 1 ? "case" : "cases") +
      ". Start empty instead? Cancel keeps them.", "Start empty", function () {
      A.lsSet(A.BEFORE_NEW_KEY, saved);
      A.knownEarned = null;
      send({ action: "reset" });
    });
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
    if (window.NoyvjDifficulty) window.NoyvjDifficulty.mount("#difficulty-slot", { game: "saboteur-puzzle", collapsible: true, descriptions: {
      easy: "More help: statements that clash are labelled and the contradiction check says why. Clean seal within two names.",
      normal: "The check outlines marks that clash. Clean seal for the right first name.",
      hard: "The check only says something is wrong. Clean seal needs the first name and no conflict hint." } });
    if (choice === "new" && cleared) offerEmptyLog(saved, cleared);
    await changelog;
    A.initTutorial();
  }

  wire();
  boot().catch(function (err) {
    $("engine-status").textContent = "The case desk could not start (" + err + "). Reload to try again.";
  });
})();
