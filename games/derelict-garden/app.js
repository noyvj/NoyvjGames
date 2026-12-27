/* Derelict Garden (loads last): wire() and boot(). Glue only: it starts the Python engine, hands every request to it and keeps the save in step. All the
   rules live in game.py and the modules listed in DerelictGardenApp.ENGINE_MODULES. */
(function () {
  "use strict";

  var A = window.DerelictGardenApp;
  var $ = A.$, send = A.send;

  function wire() {
    $("toast").addEventListener("click", function () { A.showToast(""); });
    A.wireDeck();
    A.wirePanels();
    A.wireKit();
    $("reset-button").addEventListener("click", function () {
      A.askThen("derelict-garden-reset", "Start over? The whole garden, every restored section and the Greenhouse Book will be erased.", "Erase it", function () {
        A.knownEarned = null;
        send({ action: "reset" });
      });
    });
    // The save widget loads a save straight into the engine; this redraws afterwards.
    window.derelictGardenRefresh = function () { if (A.engine) { A.knownEarned = null; send({ action: "open" }); A.persist(); } };   // a loaded save must survive a reload
  }

  function progressCount(text) {
    try { return Number(JSON.parse(text).placements) || 0; } catch (e) { return 0; }
  }

  // New Game is the only big button for a signed-out player with no save code, and their garden lives in this browser. So it is never emptied without
  // asking, and a copy is kept even then.
  function offerEmpty(saved, placed) {
    A.askThen("derelict-garden-new-game", "This browser already has a garden with " + placed + " placements. Start empty instead? Cancel keeps it.",
      "Start empty", function () {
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
    var sources = await Promise.all(A.ENGINE_MODULES.map(source));
    A.ENGINE_MODULES.forEach(function (m, i) { pyodide.FS.writeFile(m, sources[i], { encoding: "utf8" }); });
    await pyodide.runPythonAsync(await source("game.py"));
    window.pyodide = pyodide;   // the shared save widget looks for it
    $("engine-status").textContent = "";
    // The opening screen (shared/opening-screen.js) answers first. A.engine stays unset until then, so no key press can write over the local save.
    var choice = "continue";
    try { if (window.NoyvjOpeningScreen && window.NoyvjOpeningScreen.choice) choice = await window.NoyvjOpeningScreen.choice; } catch (e) { choice = "continue"; }
    var saved = A.lsGet(A.STORE_KEY);
    var placed = progressCount(saved);
    if (choice === "new" && !placed) saved = null;
    A.engine = { handle: pyodide.globals.get("handle"), getState: pyodide.globals.get("get_state"), loadState: pyodide.globals.get("load_state") };
    if (saved && saved !== "{}") {
      A.lsSet(A.BACKUP_KEY, saved);      // kept until the next good save, so a load problem can never cost the player a garden
      try { A.engine.loadState(pyodide.toPy(JSON.parse(saved))); } catch (e) { /* a bad save never blocks play */ }
    }
    send({ action: "open" });
    A.sendDifficulty();
    if (choice === "new" && placed) offerEmpty(saved, placed);
    await changelog;
    A.initTutorial();
  }

  wire();
  boot().catch(function (err) {
    $("engine-status").textContent = "The garden deck could not start (" + err + "). Reload to try again.";
  });
})();
