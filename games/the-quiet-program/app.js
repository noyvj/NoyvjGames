/* The Quiet Program (loads last): wire() and boot(). Glue only: it starts the Python engine, hands every request to it and keeps the save in step.
   All the rules live in game.py and the modules listed in QuietProgramApp.ENGINE_MODULES. */
(function () {
  "use strict";

  var A = window.QuietProgramApp;
  var $ = A.$, send = A.send;

  function forget() { A.knownEarned = null; A.shownChapter = null; A.shownEvening = null; }

  function wire() {
    $("toast").addEventListener("click", function () { A.showToast(""); });
    A.wireBoard();
    A.wirePanels();
    A.wireKit();
    $("reset-button").addEventListener("click", function () {
      A.askThen("the-quiet-program-reset", "Start over? Kept Evenings, memory fragments, Quiet Hours and endings will be erased.", "Erase them", function () {
        forget();
        send({ action: "reset" });
      });
    });
    // The save widget loads a save straight into the engine; this redraws afterwards.
    window.quietProgramRefresh = function () { if (A.engine) { forget(); send({ action: "open" }); A.persist(); } };   // a loaded save must survive a reload
  }

  function startedCount(text) {
    try { var data = JSON.parse(text); return Object.keys(data.won || {}).length + Object.keys(data.plans || {}).length; } catch (e) { return 0; }
  }

  // New Game is the only big button for a signed-out player with no save code, and their progress lives in this browser. So it is never emptied without
  // asking, and a copy is kept even then.
  function offerEmpty(saved, started) {
    A.askThen("the-quiet-program-new-game", "This browser already has " + started + " started " + (started === 1 ? "Evening" : "Evenings") +
      ". Start empty instead? Cancel keeps them.", "Start empty", function () {
      A.lsSet(A.BEFORE_NEW_KEY, saved);
      forget();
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
    var sources = await Promise.all(A.ENGINE_MODULES.map(source));
    A.ENGINE_MODULES.forEach(function (name, i) { pyodide.FS.writeFile(name, sources[i], { encoding: "utf8" }); });
    await pyodide.runPythonAsync(await source("game.py"));
    window.pyodide = pyodide;   // the shared save widget looks for it
    $("engine-status").textContent = "";
    // The opening screen (shared/opening-screen.js) answers first. A.engine stays unset until then, so no key press can write over the local save.
    var choice = "continue";
    try { if (window.NoyvjOpeningScreen && window.NoyvjOpeningScreen.choice) choice = await window.NoyvjOpeningScreen.choice; } catch (e) { choice = "continue"; }
    var saved = A.lsGet(A.STORE_KEY);
    var started = startedCount(saved);
    if (choice === "new" && !started) saved = null;
    A.engine = { handle: pyodide.globals.get("handle"), getState: pyodide.globals.get("get_state"), loadState: pyodide.globals.get("load_state") };
    if (saved && saved !== "{}") {
      A.lsSet(A.BACKUP_KEY, saved);      // kept until the next good save, so a load problem can never cost the player a game
      try { A.engine.loadState(pyodide.toPy(JSON.parse(saved))); } catch (e) { /* a bad save never blocks play */ }
    }
    A.sendDifficulty();
    if (choice === "new" && started) offerEmpty(saved, started);
    await changelog;
    A.initTutorial();
  }

  wire();
  boot().catch(function (err) {
    $("engine-status").textContent = "The line could not be reached (" + err + "). Reload to try again.";
  });
})();
