/* Shared Station (loads last): wire() and boot(). Glue only: it starts the Python engine, hands every request to it and keeps the save in step. All the
   rules live in game.py and the modules listed in SharedStationApp.ENGINE_MODULES. */
(function () {
  "use strict";

  var A = window.SharedStationApp;
  var $ = A.$, send = A.send;

  function wire() {
    $("toast").addEventListener("click", function () { A.showToast(""); });
    A.wireStation();
    A.wireKit();
    $("reset-button").addEventListener("click", function () {
      A.askThen("shared-station-reset", "Clear the station's memory? Remembered lights, visits and waves are forgotten. Your games are not touched, and rooms relight from them.", "Clear it", function () {
        A.knownEarned = null;
        send({ action: "reset" });
        A.scan(true);
      });
    });
    // The save widget loads a save straight into the engine; this redraws afterwards.
    window.sharedStationRefresh = function () { if (A.engine) { A.knownEarned = null; send({ action: "open" }); A.persist(); } };
    // Coming back from a game in another tab, look again (at most twice a minute).
    document.addEventListener("visibilitychange", function () {
      if (document.visibilityState === "visible" && A.engine && Date.now() - A.lastScan > 30000) A.scan(true);
    });
    window.addEventListener("hashchange", function () {
      var found = /^#(card|wave)=(.*)$/.exec(location.hash);
      if (!found || !A.engine) return;
      history.replaceState(null, "", location.pathname + location.search);
      A.openLink({ kind: found[1], code: decodeURIComponent(found[2]) });
    });
  }

  function litCount(text) {
    try { var data = JSON.parse(text); return (data.lit || []).length + (data.shelf || []).length; } catch (e) { return 0; }
  }

  // New Game is the only big button for a signed-out player with no save code, and their station lives in this browser. So it is never emptied without
  // asking, and a copy is kept even then.
  function offerEmpty(saved) {
    A.askThen("shared-station-new-game", "This browser already remembers a station. Start with an empty memory instead? Cancel keeps it. Either way your games are not touched.", "Start empty", function () {
      A.lsSet(A.BEFORE_NEW_KEY, saved);
      A.knownEarned = null;
      send({ action: "reset" });
      A.scan(true);
    });
  }

  // ---- difficulty (shared/difficulty.js keeps the choice; the engine is told and only changes the suggestion ladder) ----
  var DIFF_TEXT = {
    easy: "The first suggestion opens the nudge and the hint together.",
    normal: "The station as designed: nudge, then hint, then where to start.",
    hard: "Suggestions stop at the hint; there is no answer step."
  };
  function wireDifficulty() {
    if (!window.NoyvjDifficulty) return;
    window.NoyvjDifficulty.mount("#difficulty-slot", { game: "shared-station", collapsible: true, descriptions: DIFF_TEXT });
    window.NoyvjDifficulty.onChange(function (d) { if (d.game === "shared-station") send({ action: "difficulty", level: d.level }); });
    send({ action: "difficulty", level: window.NoyvjDifficulty.get("shared-station") });
  }

  async function source(url) {
    var response = await fetch(url, { cache: "no-cache" });
    if (!response.ok) throw new Error(url + " did not load");
    return response.text();
  }

  async function boot() {
    var changelog = A.loadChangelog();
    var pyodide = await window.loadPyodide();
    var names = A.DATA_FILES.concat(A.ENGINE_MODULES);
    var sources = await Promise.all(names.map(source));
    names.forEach(function (name, i) { pyodide.FS.writeFile(name, sources[i], { encoding: "utf8" }); });
    await pyodide.runPythonAsync(await source("game.py"));
    window.pyodide = pyodide;   // the shared save widget looks for it
    $("engine-status").textContent = "";
    // The opening screen (shared/opening-screen.js) answers first. A.engine stays unset until then, so no key press can write over the local save.
    var choice = "continue";
    try { if (window.NoyvjOpeningScreen && window.NoyvjOpeningScreen.choice) choice = await window.NoyvjOpeningScreen.choice; } catch (e) { choice = "continue"; }
    var saved = A.lsGet(A.STORE_KEY);
    var remembered = litCount(saved);
    if (choice === "new" && !remembered) saved = null;
    A.engine = { handle: pyodide.globals.get("handle"), getState: pyodide.globals.get("get_state"), loadState: pyodide.globals.get("load_state") };
    if (saved && saved !== "{}") {
      A.lsSet(A.BACKUP_KEY, saved);      // kept until the next good save, so a load problem can never cost the player a station
      try { A.engine.loadState(pyodide.toPy(JSON.parse(saved))); } catch (e) { /* a bad save never blocks the station */ }
    }
    send({ action: "open" });
    wireDifficulty();
    A.openLink(window.SHARED_STATION_LINK);
    var scanned = A.scan(true);
    if (choice === "new" && remembered) offerEmpty(saved);
    await changelog;
    A.initTutorial();
    await scanned;
  }

  wire();
  boot().catch(function (err) {
    $("engine-status").textContent = "The station could not start (" + err + "). Reload to try again.";
  });
})();
