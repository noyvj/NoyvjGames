/* Robot Repair Shop, the last part: wire() and boot(). Glue only: it starts the Python engine, hands every request to it and keeps the save in
   step. All the rules live in game.py and the modules listed in RobotRepairApp.ENGINE_MODULES. */
(function () {
  "use strict";

  var A = window.RobotRepairApp;
  var $ = A.$, send = A.send;

  function wire() {
    $("toast").addEventListener("click", function () { A.showToast(""); });
    A.wireBench();
    A.wirePanels();
    A.wireKit();
    $("reset-button").addEventListener("click", function () {
      A.askThen("robot-repair-shop-reset", "Start the whole shop over? Your fixed robots, friends, gifts and tally will be erased.", "Erase it", function () {
        A.knownEarned = null;
        A.clearPicked();
        send({ action: "reset" });
      });
    });
    // The save widget loads a save straight into the engine; this redraws afterwards.
    window.robotRepairShopRefresh = function () { if (A.engine) { A.clearPicked(); A.knownEarned = null; send({ action: "open" }); A.persist(); } };   // a loaded save must survive a reload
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
    A.engine = { handle: pyodide.globals.get("handle"), getState: pyodide.globals.get("get_state"), loadState: pyodide.globals.get("load_state") };
    var saved = A.lsGet(A.STORE_KEY);
    if (saved && saved !== "{}") {
      A.lsSet(A.BACKUP_KEY, saved);      // kept until the next good save, so a load problem can never cost the player a game
      try { A.engine.loadState(pyodide.toPy(JSON.parse(saved))); } catch (e) { /* a bad save never blocks play */ }
    }
    $("engine-status").textContent = "";
    A.sendDifficulty();
    await changelog;
    A.initTutorial();
  }

  wire();
  boot().catch(function (err) {
    $("engine-status").textContent = "The shop could not open (" + err + "). Reload to try again.";
  });
})();
