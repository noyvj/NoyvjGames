/* Overclock, part 1: shared helpers, the list of engine files, talking to the engine and the render registry. Glue only: every rule, forecast and score is
   the engine's answer (game.py and the modules it imports); the page decides nothing about the game. */
(function () {
  "use strict";

  var A = window.OverclockApp = {
    view: null,                // the last whole view the engine returned
    engine: null,
    renderers: [],             // each part registers one; render() calls them all after every reply
    ui: { selected: null, overclock: false },
    STORE_KEY: "overclock:state",
    BACKUP_KEY: "overclock:state-backup",
    BEFORE_NEW_KEY: "overclock:before-new",
    ENGINE_MODULES: ["content.py", "engine.py", "run.py", "search.py", "progress.py", "words.py", "view.py", "goals.py", "achievements.py", "hints.py", "look.py"],
    CONTENT_FILES: ["modules", "ships", "enemies", "sectors", "tree"]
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
  A.button = function (cls, text, onClick) {
    var b = A.el("button", cls, text);
    b.type = "button";
    if (onClick) b.addEventListener("click", onClick);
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
  A.sound = function (name) { if (window.NoyvjSfx) window.NoyvjSfx.play(name); };
  A.askThen = function (id, message, confirmLabel, go, allowSkip) {
    if (window.ConfirmDialog) window.ConfirmDialog.ask({ id: id, message: message, confirmLabel: confirmLabel, allowSkip: allowSkip !== false, onConfirm: go });
    else go();
  };
  A.wirePanelToggle = function (buttonId, panelId) {
    $(buttonId).addEventListener("click", function () {
      $(panelId).hidden = !$(panelId).hidden;
      $(buttonId).setAttribute("aria-expanded", String(!$(panelId).hidden));
    });
  };
  /* Rebuild a node's children only when what they show has changed, so focus and scroll are left alone. Focus is put back on the same data-key. */
  A.rebuild = function (node, sig, build) {
    if (node.dataset.sig === sig) return false;
    var had = document.activeElement && node.contains(document.activeElement) ? document.activeElement.getAttribute("data-key") : null;
    node.dataset.sig = sig;
    node.textContent = "";
    build();
    if (had) {
      var again = node.querySelector('[data-key="' + had + '"]');
      if (again) again.focus();
    }
    return true;
  };

  // Phone and Desktop layouts make the enemy's intents something to point at or press (app-9-card.js).
  A.intentsPressable = function () { return window.NOYVJ_LAYOUT === "pc" || (A.isPhone ? A.isPhone() : false); };

  A.render = function () { A.renderers.forEach(function (fn) { fn(); }); };

  A.persist = function () {
    try {
      var proxy = A.engine.getState();
      var obj = proxy.toJs({ dict_converter: Object.fromEntries });
      if (proxy.destroy) proxy.destroy();
      A.lsSet(A.STORE_KEY, JSON.stringify(obj));
    } catch (e) { /* the save widget keeps the real copy */ }
  };

  // A read-only question (look.py): what would happen if ... It changes nothing, so it never saves or redraws.
  A.peek = function (request) {
    if (!A.engine) return null;
    return JSON.parse(A.engine.peek(JSON.stringify(request)));
  };

  A.send = function (request) {
    if (!A.engine) return null;
    var result = JSON.parse(A.engine.handle(JSON.stringify(request)));
    if (result.error) { $("engine-status").textContent = "Something went wrong: " + result.error; return null; }
    A.previous = A.view;
    A.view = result;
    A.lastAction = request.action;
    if (request.action !== "open") A.showToast("");
    A.render();
    if (request.action !== "open" && result.message) A.announce(result.message);
    if (request.action !== "open") A.persist();
    return result;
  };
})();
