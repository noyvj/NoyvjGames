/* Space Museum (loads last): wire() and boot(). Glue only: it starts the Python engine, hands every request to it and keeps the save in step. All the
   rules live in game.py and the modules listed in SpaceMuseumApp.ENGINE_MODULES. */
(function () {
  "use strict";

  var A = window.SpaceMuseumApp;
  var $ = A.$, send = A.send;

  function onKey(e) {
    if (!A.engine || !A.view || e.ctrlKey || e.metaKey || e.altKey || e.defaultPrevented) return;
    var t = e.target;
    if (t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.tagName === "SELECT" || t.isContentEditable)) return;
    if (document.querySelector('#opening-screen, #confirm-dialog-overlay, .tutorial-overlay:not([hidden]), [role="dialog"]:not([hidden])')) return;
    var key = e.key.toLowerCase();
    if (/^[1-9]$/.test(key)) {
      if (A.view.room.slots[Number(key) - 1]) A.useSlot(key);
    } else if (key === "h") { if (!$("hint-button").hidden) $("hint-button").click(); }
    else if (key === "[") send({ action: "step", by: -1 });
    else if (key === "]") send({ action: "step", by: 1 });
    else if (key === "r") { var obj = A.objectById(A.selected); if (obj && obj.at) A.removeObject(obj.id); else return; }
    else if (key === "escape" && A.selected) { A.selected = ""; A.render(); }
    else return;
    e.preventDefault();
  }

  function wire() {
    $("toast").addEventListener("click", function () { A.showToast(""); });
    A.wireRoom();
    A.wireTray();
    A.wirePanels();
    A.wireDifficulty();
    A.wireKit();
    $("reset-button").addEventListener("click", function () {
      A.askThen("space-museum-reset", "Start over? Every layout, lamp and find will be cleared.", "Clear them", function () {
        A.selected = "";
        A.knownEarned = null;
        send({ action: "reset" });
      });
    });
    document.addEventListener("keydown", onKey);
    // The save widget loads a save straight into the engine; this redraws afterwards.
    window.spaceMuseumRefresh = function () { if (A.engine) { A.selected = ""; A.knownEarned = null; send({ action: "open" }); A.persist(); A.readOthers(); } };
    // Coming back from another game: pick up anything newly earned there.
    document.addEventListener("visibilitychange", function () { if (!document.hidden && A.engine) A.readOthers(); });
  }

  function progressCount(text) {
    try { var data = JSON.parse(text); return Object.keys(data.layout || {}).length + (data.done || []).length; } catch (e) { return 0; }
  }

  // New Game is the only big button for a signed-out player with no save code, and their museum lives in this browser. So it is never emptied without
  // asking, and a copy is kept even then.
  function offerEmptyMuseum(saved) {
    A.askThen("space-museum-new-game", "This browser already has a museum from an earlier visit. Start empty instead? Cancel keeps it.", "Start empty", function () {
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
    var listPromise = source("catalogue.json").catch(function () { return ""; });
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
    var list = await listPromise;
    if (list) { try { var data = JSON.parse(list); A.catalogueSlugs = Object.keys(data.games || {}); A.send({ action: "catalogue", data: data }); } catch (e) { /* objects are topped up from the games' own lists */ } }
    if (saved && saved !== "{}") {
      A.lsSet(A.BACKUP_KEY, saved);      // kept until the next good save, so a load problem can never cost the player a museum
      try { A.engine.loadState(pyodide.toPy(JSON.parse(saved))); } catch (e) { /* a bad save never blocks play */ }
    }
    A.sendDifficulty();
    if (choice === "new" && progress) offerEmptyMuseum(saved);
    await changelog;
    A.initTutorial();
    A.readOthers();
  }

  wire();
  boot().catch(function (err) {
    $("engine-status").textContent = "The museum could not be opened (" + err + "). Reload to try again.";
  });
})();
