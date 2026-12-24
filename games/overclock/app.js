/* Overclock (loads last): wire() and boot(). Glue only: it starts the Python engine, hands every request to it and keeps the save in step. All the rules
   live in game.py and the modules listed in OverclockApp.ENGINE_MODULES. */
(function () {
  "use strict";

  var A = window.OverclockApp;
  var $ = A.$, send = A.send;

  function wire() {
    $("toast").addEventListener("click", function () { A.showToast(""); });
    A.wireFight();
    A.wirePanels();
    if (A.wireKit) A.wireKit();
    if (A.wireHelp) A.wireHelp();
    // The save widget loads a save straight into the engine; this redraws afterwards.
    window.overclockRefresh = function () { if (A.engine) { A.ui.selected = null; A.knownEarned = null; send({ action: "open" }); A.persist(); } };
  }

  function medalsIn(text) {
    try {
      var medals = JSON.parse(text).progress.medals;
      return Object.keys(medals).reduce(function (n, k) { return n + medals[k].length; }, 0);
    } catch (e) { return 0; }
  }

  // New Game must never empty what is kept in this browser without asking, and a copy is kept even then.
  function offerFresh(saved, count) {
    A.askThen("overclock-new-game", "This browser already has Overclock progress (" + count + (count === 1 ? " medal" : " medals") +
      "). Start empty instead? Cancel keeps it.", "Start empty", function () {
      A.lsSet(A.BEFORE_NEW_KEY, saved);
      A.knownEarned = null;
      send({ action: "reset" });
    }, false);
  }

  async function get(url) {
    var reply = await fetch(url, { cache: "no-cache" });
    if (!reply.ok) throw new Error(url + " " + reply.status);
    return reply.text();
  }

  async function boot() {
    var changelog = A.loadChangelog ? A.loadChangelog() : null;
    var pyodide = await window.loadPyodide();
    pyodide.FS.mkdir("content");                   // relative to the engine's own folder (mkdirTree would start at the root)
    var names = A.CONTENT_FILES.map(function (n) { return "content/" + n + ".json"; }).concat(A.ENGINE_MODULES);
    var texts = await Promise.all(names.map(get));
    names.forEach(function (name, i) { pyodide.FS.writeFile(name, texts[i], { encoding: "utf8" }); });
    pyodide.FS.writeFile("achievements.json", await get("achievements.json"), { encoding: "utf8" });
    pyodide.FS.writeFile("skill_tree.py", await get("../../shared/skill_tree.py"), { encoding: "utf8" });
    await pyodide.runPythonAsync(await get("game.py"));
    window.pyodide = pyodide;   // the shared save widget looks for it
    $("engine-status").textContent = "";
    // The opening screen (shared/opening-screen.js) answers first. A.engine stays unset until then, so no key press can write over the local save.
    var choice = "continue";
    try { if (window.NoyvjOpeningScreen && window.NoyvjOpeningScreen.choice) choice = await window.NoyvjOpeningScreen.choice; } catch (e) { choice = "continue"; }
    var saved = A.lsGet(A.STORE_KEY);
    var count = medalsIn(saved);
    if (choice === "new" && !count) saved = null;
    A.engine = { handle: pyodide.globals.get("handle"), getState: pyodide.globals.get("get_state"), loadState: pyodide.globals.get("load_state"),
      peek: pyodide.globals.get("peek") };
    if (saved && saved !== "{}") {
      A.lsSet(A.BACKUP_KEY, saved);      // kept until the next good save, so a load problem can never cost the player a game
      try { A.engine.loadState(pyodide.toPy(JSON.parse(saved))); } catch (e) { /* a bad save never blocks play */ }
    }
    if (A.sendDifficulty) A.sendDifficulty(); else send({ action: "open" });
    if (choice === "new" && count) offerFresh(saved, count);
    await changelog;
    if (A.initTutorial) A.initTutorial();
    if (A.initMobile) A.initMobile();
  }

  wire();
  boot().catch(function (err) {
    $("engine-status").textContent = "The reactor could not start (" + err + "). Reload to try again.";
  });
})();
