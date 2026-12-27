/* Radio Decode (loads last): wire() and boot(). Glue only: it starts the Python engine, hands every request to it and keeps the save in step. All the
   rules live in game.py and the modules listed in RadioDecodeApp.ENGINE_MODULES. */
(function () {
  "use strict";

  var A = window.RadioDecodeApp;
  var $ = A.$, send = A.send;

  function wire() {
    $("toast").addEventListener("click", function () { A.showToast(""); });
    A.wireReceiver();
    A.wireBench();
    A.wirePanels();
    if (A.wireKit) A.wireKit();
    $("reset-button").addEventListener("click", function () {
      A.askThen("radio-decode-reset", "Start the Logbook over? Your decoded messages, readings and tally will be erased.", "Erase it", function () {
        A.knownEarned = null;
        send({ action: "reset" });
      });
    });
    // The save widget loads a save straight into the engine; this redraws afterwards.
    window.radioDecodeRefresh = function () { if (A.engine) { A.knownEarned = null; send({ action: "open" }); A.persist(); } };   // a loaded save must survive a reload
  }

  function filedCount(text) {
    try { return (JSON.parse(text).filed || []).length; } catch (e) { return 0; }
  }

  // New Game is the only big button for a signed-out player with no save code, and their Logbook lives in this browser. So it is never emptied without
  // asking, and a copy is kept even then.
  function offerEmptyLogbook(saved, filed) {
    A.askThen("radio-decode-new-game", "This browser already has a Logbook with " + filed + " decoded " + (filed === 1 ? "message" : "messages") +
      ". Start an empty one instead? Cancel keeps it.", "Start an empty Logbook", function () {
      A.lsSet(A.BEFORE_NEW_KEY, saved);
      A.knownEarned = null;
      send({ action: "reset" });
    });
  }

  async function boot() {
    var changelog = A.loadChangelog ? A.loadChangelog() : null;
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
    var filed = filedCount(saved);
    if (choice === "new" && !filed) saved = null;
    A.engine = { handle: pyodide.globals.get("handle"), getState: pyodide.globals.get("get_state"), loadState: pyodide.globals.get("load_state") };
    if (saved && saved !== "{}") {
      A.lsSet(A.BACKUP_KEY, saved);      // kept until the next good save, so a load problem can never cost the player a game
      try { A.engine.loadState(pyodide.toPy(JSON.parse(saved))); } catch (e) { /* a bad save never blocks play */ }
    }
    if (A.sendDifficulty) A.sendDifficulty(); else send({ action: "open" });
    if (choice === "new" && filed) offerEmptyLogbook(saved, filed);
    await changelog;
    if (A.initTutorial) A.initTutorial();
  }

  wire();
  boot().catch(function (err) {
    $("engine-status").textContent = "The receiver could not start (" + err + "). Reload to try again.";
  });
})();
