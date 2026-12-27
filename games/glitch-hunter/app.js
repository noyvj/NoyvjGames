/* Glitch Hunter (loads last): wire() and boot(). Glue only: it starts the Python engine, hands every request to it and keeps the save in step. All the
   rules live in game.py and the modules listed in GlitchHunterApp.ENGINE_MODULES. */
(function () {
  "use strict";

  var A = window.GlitchHunterApp;
  var $ = A.$, send = A.send;

  function wire() {
    $("toast").addEventListener("click", function () { A.showToast(""); });
    A.wireBoard();
    A.wirePanels();
    A.wireKit();
    $("newgame-button").addEventListener("click", function () {
      A.askThen("glitch-hunter-newgame", "Start over? Every page of the Glitch Log and every signed-off room will be erased.", "Erase it", function () {
        A.knownEarned = null;
        send({ action: "newgame" });
      });
    });
    // The save widget loads a save straight into the engine; this redraws afterwards.
    window.glitchHunterRefresh = function () { if (A.engine) { A.knownEarned = null; send({ action: "open" }); A.persist(); } };   // a loaded save must survive a reload
  }

  function pageCount(text) {
    try {
      var found = JSON.parse(text).found || {};
      return Object.keys(found).reduce(function (n, room) { return n + Object.keys(found[room]).length; }, 0);
    } catch (e) { return 0; }
  }

  // New Game is the only big button for a signed-out player with no save code, and their log lives in this browser. So it is never emptied without
  // asking, and a copy is kept even then.
  function offerEmpty(saved, pages) {
    A.askThen("glitch-hunter-new-game", "This browser already has a Glitch Log with " + pages + " pages filled. Start empty instead? Cancel keeps it.",
      "Start empty", function () {
        A.lsSet(A.BEFORE_NEW_KEY, saved);
        A.knownEarned = null;
        send({ action: "newgame" });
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
    var pages = pageCount(saved);
    if (choice === "new" && !pages) saved = null;
    A.engine = { handle: pyodide.globals.get("handle"), getState: pyodide.globals.get("get_state"), loadState: pyodide.globals.get("load_state") };
    if (saved && saved !== "{}") {
      A.lsSet(A.BACKUP_KEY, saved);      // kept until the next good save, so a load problem can never cost the player a log
      try { A.engine.loadState(pyodide.toPy(JSON.parse(saved))); } catch (e) { /* a bad save never blocks play */ }
    }
    A.sendDifficulty();
    send({ action: "open" });
    if (choice === "new" && pages) offerEmpty(saved, pages);
    await changelog;
    A.initTutorial();
  }

  wire();
  boot().catch(function (err) {
    $("engine-status").textContent = "The test room could not start (" + err + "). Reload to try again.";
  });
})();
