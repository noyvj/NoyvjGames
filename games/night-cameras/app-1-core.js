/* Night Cameras, part 1: shared helpers, the list of engine modules, talking to the engine and the render registry. Glue only: every picture, every
   contradiction and every suggestion is the engine's answer (game.py and the modules it imports). */
(function () {
  "use strict";

  var A = window.NightCamerasApp = {
    view: null,                // the last whole view the engine returned
    engine: null,
    renderers: [],             // functions each part registers; render() calls them all after every reply
    knownEarned: null,         // achievement ids earned in the last view (null until the first view, so loading never toasts)
    lastAction: "",
    STORE_KEY: "night-cameras:state",
    BACKUP_KEY: "night-cameras:state-backup",
    BEFORE_NEW_KEY: "night-cameras:before-new",     // what was here when New Game was chosen
    ENGINE_MODULES: ["cast.py", "areas.py", "world.py", "solver.py", "cases_1.py", "cases_2.py", "cases_3.py", "cases_4.py", "cases_5.py",
      "cases_6.py", "cases.py", "frames.py", "render.py", "notebook.py", "explain.py", "achievements.py", "state.py", "info.py", "view.py"]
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
    var node = A.el("button", cls, text);
    node.type = "button";
    if (onClick) node.addEventListener("click", onClick);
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

  A.render = function () {
    var active = document.activeElement;
    var key = active && active.getAttribute ? active.getAttribute("data-focus") : null;
    A.renderers.forEach(function (fn) { fn(); });
    if (key && !document.body.contains(active)) {
      var again = document.querySelector('[data-focus="' + key + '"]');
      if (again) again.focus({ preventScroll: true });
    }
  };

  A.persist = function () {
    try {
      var proxy = A.engine.getState();
      var obj = proxy.toJs({ dict_converter: Object.fromEntries });
      if (proxy.destroy) proxy.destroy();
      A.lsSet(A.STORE_KEY, JSON.stringify(obj));
    } catch (e) { /* the save widget keeps the real copy */ }
  };

  A.send = function (request) {
    if (!A.engine) return null;
    var result = JSON.parse(A.engine.handle(JSON.stringify(request)));
    if (result.error) { $("engine-status").textContent = "Something went wrong: " + result.error; return null; }
    A.view = result;
    A.lastAction = request.action;
    A.showToast("");
    A.render();
    if (request.action !== "open" && request.action !== "difficulty") {
      if (result.message) A.announce(result.message);
      A.persist();
    }
    return result;
  };
})();
