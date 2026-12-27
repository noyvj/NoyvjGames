/* Orbit Maths (loads last): wire() and boot(). Glue only: it starts the Python engine, hands every request to it and keeps the save in step. All the
   rules live in game.py and the modules listed in OrbitMathsApp.ENGINE_MODULES. */
(function () {
  "use strict";

  var A = window.OrbitMathsApp;
  var $ = A.$, send = A.send;

  function wire() {
    $("toast").addEventListener("click", function () { A.showToast(""); });
    A.wireSheet();
    if (A.wirePanels) A.wirePanels();
    if (A.wireKit) A.wireKit();
    $("reset-button").addEventListener("click", function () {
      A.askThen("orbit-maths-reset", "Start the checklist over? Your ticked items, notebook and records will be erased.", "Erase it", function () {
        A.knownEarned = null;
        send({ action: "reset" });
      });
    });
    // The save widget loads a save straight into the engine; this redraws afterwards.
    window.orbitMathsRefresh = function () { if (A.engine) { A.knownEarned = null; send({ action: "open" }); A.persist(); } };   // a loaded save must survive a reload
  }

  function tickedCount(text) {
    try { return (JSON.parse(text).ticked || []).length; } catch (e) { return 0; }
  }

  // New Game is the only big button for a signed-out player with no save code, and their checklist lives in this browser. So it is never emptied
  // without asking, and a copy is kept even then.
  function offerFreshChecklist(saved, ticked) {
    A.askThen("orbit-maths-new-game", "This browser already has a checklist with " + ticked + " ticked " + (ticked === 1 ? "item" : "items") +
      ". Start an empty one instead? Cancel keeps it.", "Start an empty checklist", function () {
      A.lsSet(A.BEFORE_NEW_KEY, saved);
      A.knownEarned = null;
      send({ action: "reset" });
    });
  }

  async function fetchText(url) {
    var response = await fetch(url, { cache: "no-cache" });
    if (!response.ok) throw new Error(url + " " + response.status);
    return response.text();
  }

  async function boot() {
    var changelog = A.loadChangelog ? A.loadChangelog() : null;
    var pyodide = await window.loadPyodide();
    var files = A.SHARED_MODULES.map(function (n) { return ["../../shared/" + n, n]; })
      .concat(A.ENGINE_MODULES.map(function (n) { return [n, n]; }));
    for (var i = 0; i < files.length; i++) pyodide.FS.writeFile(files[i][1], await fetchText(files[i][0]), { encoding: "utf8" });
    await pyodide.runPythonAsync(await fetchText("game.py"));
    window.pyodide = pyodide;   // the shared save widget looks for it
    $("engine-status").textContent = "";
    // The opening screen (shared/opening-screen.js) answers first. A.engine stays unset until then, so no key press can write over the local save.
    var choice = "continue";
    try { if (window.NoyvjOpeningScreen && window.NoyvjOpeningScreen.choice) choice = await window.NoyvjOpeningScreen.choice; } catch (e) { choice = "continue"; }
    var saved = A.lsGet(A.STORE_KEY);
    var ticked = tickedCount(saved);
    if (choice === "new" && !ticked) saved = null;
    A.engine = { handle: pyodide.globals.get("handle"), getState: pyodide.globals.get("get_state"), loadState: pyodide.globals.get("load_state") };
    if (saved && saved !== "{}") {
      A.lsSet(A.BACKUP_KEY, saved);      // kept until the next good save, so a load problem can never cost the player a game
      try { A.engine.loadState(pyodide.toPy(JSON.parse(saved))); } catch (e) { /* a bad save never blocks play */ }
    }
    if (A.sendDifficulty) A.sendDifficulty(); else send({ action: "open" });
    if (choice === "new" && ticked) offerFreshChecklist(saved, ticked);
    await changelog;
    if (A.initTutorial) A.initTutorial();
  }

  wire();
  boot().catch(function (err) {
    $("engine-status").textContent = "The pad could not start (" + err + "). Reload to try again.";
  });
})();
