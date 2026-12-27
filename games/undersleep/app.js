/* Undersleep (loads last): wire() and boot(). Glue only: it starts the Python engine, hands every request to it and keeps the save in step.
   All the rules live in game.py and the modules listed in UndersleepApp.ENGINE_MODULES. */
(function () {
  "use strict";

  var A = window.UndersleepApp;
  var $ = A.$, send = A.send;

  function wire() {
    $("toast").addEventListener("click", function () { A.showToast(""); });
    A.wirePlan();
    A.wireHome();
    A.wireKit();
    A.wireStory();
    A.wireYou();
    $("intro-close").addEventListener("click", function () { send({ action: "dismiss_intro" }); $("plan-panel").focus(); });
    $("reset-button").addEventListener("click", function () {
      A.askThen("undersleep-reset", "Start over? Every day, the home, the cast and the stories will be erased.", "Erase them", function () {
        A.knownEarned = null;
        A.selected = null;
        send({ action: "reset" });
      });
    });
    // The save widget loads a save straight into the engine; this redraws afterwards.
    window.undersleepRefresh = function () { if (A.engine) { A.knownEarned = null; A.selected = null; A.forgetDebrief(); send({ action: "open" }); A.persist(); } };   // a loaded save must survive a reload
    if (window.NoyvjDifficulty) window.NoyvjDifficulty.onChange(function () { if (A.engine) send({ action: "open" }); });
  }

  A.renderers.push(function () { $("intro-card").hidden = Boolean(A.view.intro_seen) || A.view.days_done > 0; });

  function daysIn(text) {
    try {
      var runs = JSON.parse(text).runs || {};
      return Object.keys(runs).reduce(function (n, k) { return n + ((runs[k].body || {}).day || 0); }, 0);
    } catch (e) { return 0; }
  }

  // New Game is the only big button for a signed-out player with no save code, and their progress lives in this browser. So it is never
  // emptied without asking, and a copy is kept even then.
  function offerEmpty(saved, days) {
    A.askThen("undersleep-new-game", "This browser already has " + days + " lived " + (days === 1 ? "day" : "days") +
      ". Start empty instead? Cancel keeps them.", "Start empty", function () {
      A.lsSet(A.BEFORE_NEW_KEY, saved);
      A.knownEarned = null;
      send({ action: "reset" });
    });
  }

  // A kept slot (Desktop) goes in the way a save from the widget does; what was in play is kept aside first.
  A.loadStateText = function (text) {
    A.lsSet(A.BEFORE_NEW_KEY, A.stateText());
    A.engine.loadState(A.pyodide.toPy(JSON.parse(text)));
    A.persist();
  };

  async function source(url) {
    var response = await fetch(url, { cache: "no-cache" });
    if (!response.ok) throw new Error(url + " did not load");
    return response.text();
  }

  async function boot() {
    var changelog = A.loadChangelog ? A.loadChangelog() : null;
    var pyodide = A.pyodide = await window.loadPyodide();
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
    var days = daysIn(saved);
    if (choice === "new" && !days) saved = null;
    A.engine = { handle: pyodide.globals.get("handle"), getState: pyodide.globals.get("get_state"), loadState: pyodide.globals.get("load_state") };
    if (saved && saved !== "{}") {
      A.lsSet(A.BACKUP_KEY, saved);      // kept until the next good save, so a load problem can never cost the player a game
      try { A.engine.loadState(pyodide.toPy(JSON.parse(saved))); } catch (e) { /* a bad save never blocks play */ }
    }
    send({ action: "open" });
    if (window.NoyvjDifficulty) window.NoyvjDifficulty.mount("#difficulty-slot", { game: "undersleep", collapsible: true, descriptions: {
      easy: "More help: each block shows how well its hour suits it, out of 100, and stars are easier to earn.",
      normal: "Each block says whether its hour is bright, fair or low.",
      hard: "No hints on the blocks: read the wave yourself. Stars ask a little more." } });
    if (choice === "new" && days) offerEmpty(saved, days);
    await changelog;
    if (A.initTutorial) A.initTutorial();
  }

  wire();
  boot().catch(function (err) {
    $("engine-status").textContent = "The day could not start (" + err + "). Reload to try again.";
  });
})();
