/* Food Bank (loads last): wire() and boot(). Glue only: it starts the Python engine, hands every request to it and keeps the save in step. All the
   rules live in game.py and the modules listed in FoodBankApp.ENGINE_MODULES. */
(function () {
  "use strict";

  var A = window.FoodBankApp;
  var $ = A.$, send = A.send;

  function onKey(e) {
    if (!A.engine || !A.view || e.ctrlKey || e.metaKey || e.altKey || e.defaultPrevented) return;
    var t = e.target;
    if (t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.tagName === "SELECT" || t.isContentEditable)) return;
    if (document.querySelector('#opening-screen, #confirm-dialog-overlay, .tutorial-overlay:not([hidden]), [role="dialog"]:not([hidden])')) return;
    var key = e.key.toLowerCase();
    if (/^[1-6]$/.test(key)) {
      var family = A.view.families[Number(key) - 1];
      if (family) A.send({ action: "select", family: family.id });
    } else if (key === "[" || key === "]") A.send({ action: "day", day: (A.view.week.day + (key === "]" ? 0 : 5)) % 7 + 1 });
    else if (key === "c") { if (!$("clear-button").disabled) $("clear-button").click(); }
    else if (key === "u") $("undo-button").click();
    else if (key === "h") { if (!$("hint-button").hidden) $("hint-button").click(); }
    else if (key === "n") $("next-button").click();
    else return;
    e.preventDefault();
  }

  function wire() {
    $("toast").addEventListener("click", function () { A.showToast(""); });
    A.wireWeek();
    A.wirePanels();
    A.wireKit();
    A.wireDifficulty();
    $("reset-button").addEventListener("click", function () {
      A.askThen("food-bank-reset", "Start over? Every week, stamp and person met will be erased.", "Erase them", function () {
        A.knownEarned = null;
        send({ action: "reset" });
      });
    });
    document.addEventListener("keydown", onKey);
    // The save widget loads a save straight into the engine; this redraws afterwards.
    window.foodBankRefresh = function () { if (A.engine) { A.knownEarned = null; send({ action: "open" }); A.persist(); } };   // a loaded save must survive a reload
  }

  function progressCount(text) {
    try { var data = JSON.parse(text); return Object.keys(data.drafts || {}).length + Object.keys(data.served || {}).length; } catch (e) { return 0; }
  }

  // New Game is the only big button for a signed-out player with no save code, and their progress lives in this browser. So it is never emptied without
  // asking, and a copy is kept even then.
  function offerEmptyWeeks(saved) {
    A.askThen("food-bank-new-game", "This browser already has boxes from an earlier visit. Start empty instead? Cancel keeps them.", "Start empty", function () {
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
    var sources = await Promise.all(A.ENGINE_MODULES.map(function (n) { return source(n); }));
    A.ENGINE_MODULES.forEach(function (name, i) { pyodide.FS.writeFile(name, sources[i], { encoding: "utf8" }); });
    await pyodide.runPythonAsync(await source("game.py"));
    window.pyodide = pyodide;   // the shared save widget looks for it
    $("engine-status").textContent = "";
    // The opening screen (shared/opening-screen.js) answers first. A.engine stays unset until then, so no key press can write over the local save.
    var choice = "continue";
    try { if (window.NoyvjOpeningScreen && window.NoyvjOpeningScreen.choice) choice = await window.NoyvjOpeningScreen.choice; } catch (e) { choice = "continue"; }
    var saved = A.lsGet(A.STORE_KEY);
    var progress = progressCount(saved);
    if (choice === "new" && !progress) saved = null;
    A.engine = { handle: pyodide.globals.get("handle"), getState: pyodide.globals.get("get_state"), loadState: pyodide.globals.get("load_state") };
    if (saved && saved !== "{}") {
      A.lsSet(A.BACKUP_KEY, saved);      // kept until the next good save, so a load problem can never cost the player a game
      try { A.engine.loadState(pyodide.toPy(JSON.parse(saved))); } catch (e) { /* a bad save never blocks play */ }
    }
    A.sendDifficulty();
    if (choice === "new" && progress) offerEmptyWeeks(saved);
    await changelog;
    A.initTutorial();
  }

  wire();
  boot().catch(function (err) {
    $("engine-status").textContent = "The storeroom could not be opened (" + err + "). Reload to try again.";
  });
})();
