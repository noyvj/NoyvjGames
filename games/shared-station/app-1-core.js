/* Shared Station, part 1: shared helpers, talking to the engine, and reading the player's earned achievements. Glue only: which rooms are lit, what is
   near and what a card holds are all the engine's answers (game.py and the modules it imports). The reading here only ever reads: it never writes another
   game's save and only ever asks the server for the player's own saves. */
(function () {
  "use strict";

  var A = window.SharedStationApp = {
    view: null,                // the last whole view the engine returned
    engine: null,
    renderers: [],             // functions each part registers; render() calls them all after every reply
    knownEarned: null,         // achievement ids earned in the last view (null until the first view, so loading never toasts)
    lastScan: 0,
    STORE_KEY: "shared-station:state",
    BACKUP_KEY: "shared-station:state-backup",
    BEFORE_NEW_KEY: "shared-station:before-new",
    API: "https://noyvjgames.fastapicloud.dev",
    SHARED_MODULES: [],
    DATA_FILES: ["deeds.json"],
    ENGINE_MODULES: ["deeds.py", "reader.py", "station.py", "card.py", "crews.py", "hints.py", "progress.py", "achievements.py", "render.py", "info.py"]
  };

  var $ = A.$ = function (id) { return document.getElementById(id); };
  A.lsGet = function (k) { try { return localStorage.getItem(k); } catch (e) { return null; } };
  A.lsSet = function (k, v) { try { localStorage.setItem(k, v); } catch (e) { /* convenience only */ } };
  A.setText = function (node, text) { if (node.textContent !== text) node.textContent = text; };
  A.el = function (tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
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
  A.sound = function (name) { if (window.NoyvjSfx) window.NoyvjSfx.play(name); };
  A.askThen = function (id, message, confirmLabel, go) {
    if (window.ConfirmDialog) window.ConfirmDialog.ask({ id: id, message: message, confirmLabel: confirmLabel, allowSkip: false, onConfirm: go });
    else go();
  };
  A.wirePanelToggle = function (buttonId, panelId) {
    $(buttonId).addEventListener("click", function () {
      $(panelId).hidden = !$(panelId).hidden;
      $(buttonId).setAttribute("aria-expanded", String(!$(panelId).hidden));
    });
  };
  /* Rebuild a node's children only when what they show has changed, so focus and scroll are left alone. */
  A.changed = function (node, sig) {
    if (node.dataset.sig === sig) return false;
    node.dataset.sig = sig;
    node.textContent = "";
    return true;
  };

  A.render = function () { A.renderers.forEach(function (fn) { fn(); }); };

  A.persist = function () {
    try {
      var proxy = A.engine.getState();
      var obj = proxy.toJs({ dict_converter: Object.fromEntries });
      if (proxy.destroy) proxy.destroy();
      A.lsSet(A.STORE_KEY, JSON.stringify(obj));
    } catch (e) { /* the save widget keeps the real copy */ }
  };

  A.send = function (request, quiet) {
    if (!A.engine) return null;
    var result = JSON.parse(A.engine.handle(JSON.stringify(request)));
    if (result.error) { $("engine-status").textContent = "Something went wrong: " + result.error; return null; }
    A.view = result;
    A.lastAction = request.action;
    A.showToast("");
    A.unlocked = "";
    A.render();
    if (request.action !== "open" && request.action !== "difficulty") {
      var said = quiet ? "" : result.problem || result.message;
      if (said || A.unlocked) A.announce((said + " " + A.unlocked).trim());
      A.persist();
    }
    return result;
  };

  // ---- reading the lights (read-only) ------------------------------------------------------------------------------------------------------------
  function parse(text) { try { return JSON.parse(text || "null"); } catch (e) { return null; } }
  function earnedOf(data) { return data && Array.isArray(data.achievements_earned) ? data.achievements_earned : null; }
  function add(sources, game, data) {
    var list = earnedOf(data);
    if (list && list.length) sources.push({ game: game, data: { achievements_earned: list } });
  }

  A.localSources = function () {
    var sources = [];
    A.view.games.forEach(function (game) { add(sources, game, parse(A.lsGet(game + ":state"))); });
    return sources;
  };

  async function getJson(url, headers) {
    var control = typeof AbortController === "function" ? new AbortController() : null;
    var timer = control ? setTimeout(function () { control.abort(); }, 20000) : null;
    try {
      var response = await fetch(url, { headers: headers || {}, cache: "no-store", signal: control ? control.signal : undefined });
      return response.ok ? await response.json() : null;
    } catch (e) {
      return null;
    } finally {
      if (timer) clearTimeout(timer);
    }
  }

  function gameNames(slugs) {
    var names = {};
    A.view.rooms.forEach(function (r) { if (r.game) names[r.game] = r.game_name; });
    return slugs.map(function (s) { return names[s] || s; });
  }

  /* Local saves first (instant), then the account and any save codes. Every source is added together: a light earned anywhere counts. */
  A.scan = async function (quiet) {
    if (!A.engine || A.scanning) return;
    A.scanning = true;
    A.lastScan = Date.now();
    var status = $("scan-status");
    try {
      var local = A.localSources();
      A.send({ action: "scan", sources: local }, true);
      var unlocked = A.unlocked;
      var here = local.length;
      A.setText(status, "Reading your saves...");
      var sources = local.slice();
      var token = A.lsGet("hub_bearer_token");
      var account = "Not signed in.";
      if (token) {
        var saves = await getJson(A.API + "/users/me/saves", { Authorization: "Bearer " + token });
        if (Array.isArray(saves)) {
          saves.forEach(function (s) { if (s) add(sources, s.game_id, s.save_data); });
          account = "Signed in: your account saves were read.";
        } else account = "Signed in, but your account saves could not be read just now.";
      }
      var codes = A.view.account_games.filter(function (g) { return /^[A-Za-z0-9_-]{4,64}$/.test(A.lsGet("savecode:" + g) || ""); });
      var found = await Promise.all(codes.map(function (g) { return getJson(A.API + "/saves/" + encodeURIComponent(A.lsGet("savecode:" + g))); }));
      found.forEach(function (body, i) { if (body) add(sources, codes[i], body.save_data); });
      var message = null;
      if (sources.length > local.length) {
        var reply = A.send({ action: "scan", sources: sources }, true);
        message = reply && reply.message;
        if (A.unlocked) unlocked = (unlocked + " " + A.unlocked).trim();
        else if (unlocked) A.showToast(($("toast").textContent + " " + unlocked).trim());      // the second look must not wipe the first one's news
      }
      var text = "This browser: achievements from " + here + (here === 1 ? " game. " : " games. ") + account;
      var waiting = A.view.account_games.filter(function (g) { return codes.indexOf(g) === -1; });
      if (!token && waiting.length) text += " Rooms for " + waiting.length + " games (" + gameNames(waiting).slice(0, 2).join(", ") + " and others) need you signed in on the hub, or Save pressed inside them.";
      A.setText(status, text);
      if (!quiet) A.announce(((message || A.view.message) + " " + unlocked).trim());      // a "Look again" press always gets an answer
    } finally {
      A.scanning = false;
    }
  };
})();
