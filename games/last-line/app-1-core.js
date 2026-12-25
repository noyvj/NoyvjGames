/* Last Line, part 1: shared helpers, the list of engine modules, talking to the engine and the render registry. Glue only: every rule, route and
   number is the engine's answer (game.py and the modules it imports). The page never works out where an enemy goes. */
(function () {
  "use strict";

  var A = window.LastLineApp = {
    view: null,                // the last whole view the engine returned
    engine: null,
    renderers: [],             // functions each part registers; render() calls them after every reply
    selected: null,            // the chosen plinth (a cell number)
    replay: null,              // the running replay, or null
    STORE_KEY: "last-line:state",
    RECENT_KEY: "last-line:recent",
    BACKUP_KEY: "last-line:state-backup",
    ENGINE_MODULES: ["grid.py", "content.py", "maze.py", "hedge.py", "pads.py", "waves.py", "sim.py", "progress.py", "campaign.py", "achievements.py", "info.py", "run.py", "view.py", "orders.py"],
    DATA_FILES: ["towers.json", "enemies.json", "waves.json", "levels.json"],
    SHARED_MODULES: ["seed.py"]
  };

  var $ = A.$ = function (id) { return document.getElementById(id); };
  A.lsGet = function (k) { try { return localStorage.getItem(k); } catch (e) { return null; } };
  A.lsSet = function (k, v) { try { localStorage.setItem(k, v); } catch (e) { /* convenience only */ } };
  A.setText = function (node, text) { if (node.textContent !== text) node.textContent = text; };
  A.plural = function (n, one, many) { return n + " " + (n === 1 ? one : (many || one + "s")); };
  A.el = function (tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  A.button = function (cls, text, action) {
    var b = A.el("button", cls, text);
    b.type = "button";
    if (action) b.addEventListener("click", action);
    return b;
  };
  A.announce = function (text) {
    if (!text) return;
    var live = $("announce");
    live.textContent = "";
    setTimeout(function () { live.textContent = text; }, 40);
  };
  A.showToast = function (text) {
    var t = $("toast");
    t.textContent = text;
    t.classList.toggle("on", Boolean(text));
  };
  A.askThen = function (id, message, confirmLabel, go, allowSkip) {
    if (window.ConfirmDialog) window.ConfirmDialog.ask({ id: id, message: message, confirmLabel: confirmLabel, allowSkip: Boolean(allowSkip), onConfirm: go });
    else go();
  };
  A.wirePanelToggle = function (buttonId, panelId) {
    $(buttonId).addEventListener("click", function () {
      $(panelId).hidden = !$(panelId).hidden;
      $(buttonId).setAttribute("aria-expanded", String(!$(panelId).hidden));
    });
  };

  A.settings = function () { return window.LastLineSettings.get(); };

  // Which layout this is: the Desktop page, or a phone-width window of the Classic page.
  A.isPc = window.NOYVJ_LAYOUT === "pc";
  A.isPhone = function () { return !A.isPc && window.matchMedia("(max-width: 640px)").matches; };

  // A close look at one plinth (reach, covered route cells, hits alone). A question only: nothing changes, so it is kept until something does.
  var peeks = {};
  A.peek = function (cell, kind) {
    if (!A.engine || !A.view || A.view.run.over) return null;
    var pad = A.view.pads.filter(function (p) { return p.cell === cell; })[0];
    if (!pad) return null;
    var key = [A.view.run.seed, A.view.run.mode, A.view.run.wave, cell, pad.tower ? pad.tower.id + pad.tower.level : kind].join("|");
    if (!peeks[key]) peeks[key] = JSON.parse(A.engine.handle(JSON.stringify({ action: "peek", pad: cell, kind: kind }))).peek;
    return peeks[key];
  };

  A.render = function () { A.renderers.forEach(function (fn) { fn(); }); };

  A.persist = function () {
    try {
      if (!A.engine.getState) return;
      var proxy = A.engine.getState();
      var obj = proxy.toJs({ dict_converter: Object.fromEntries });
      if (proxy.destroy) proxy.destroy();
      A.lsSet(A.STORE_KEY, JSON.stringify(obj));
    } catch (e) { /* the save widget keeps the real copy */ }
  };

  // The leaderboard (shared/leaderboard.js) hears about an endless run once, when it ends: the tower falls, or another run takes its place.
  // It keeps the best here and sends nothing unless the player ticked the box.
  A.reportRun = function (action, before, after) {
    if (!window.NoyvjLeaderboard) return;
    var fell = action === "send" && after.over === "lost" ? after : null;
    var replaced = (action === "new" || action === "level") && before && !before.over && A.view.ok ? before : null;
    var done = fell || replaced;
    if (!done || done.mode !== "endless" || done.survived < 1) return;
    var level = done.difficulty.charAt(0).toUpperCase() + done.difficulty.slice(1);
    window.NoyvjLeaderboard.report("last-line", "endless_best_wave", done.survived, done.seed + ", " + level);
  };

  // The last three towers built, newest first (this device only): the phone's quick chips and long press use them.
  A.recent = function () {
    try {
      var list = JSON.parse(A.lsGet(A.RECENT_KEY) || "[]");
      return Array.isArray(list) ? list.filter(function (k) { return typeof k === "string"; }).slice(0, 3) : [];
    } catch (e) { return []; }
  };
  function remember(kind) {
    A.lsSet(A.RECENT_KEY, JSON.stringify([kind].concat(A.recent().filter(function (k) { return k !== kind; })).slice(0, 3)));
  }

  A.send = function (request) {
    if (!A.engine) return null;
    var before = A.view && A.view.run;
    var result = JSON.parse(A.engine.handle(JSON.stringify(request)));
    if (result.error) { $("engine-status").textContent = "Something went wrong: " + result.error; return null; }
    A.view = result;
    if (request.action === "build" && result.ok) remember(request.kind);
    A.reportRun(request.action, before, result.run);
    A.showToast("");
    if (request.action !== "open") A.persist();
    if (!result.ok) A.showToast(result.message);
    else if (request.action !== "open" && request.action !== "send") A.setText($("board-message"), result.message);
    if (result.replay && A.startReplay) A.startReplay(result);
    else A.render();
    if (request.action !== "open" && request.action !== "send") A.announce(result.message);
    return result;
  };
})();
