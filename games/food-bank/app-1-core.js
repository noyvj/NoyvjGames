/* Food Bank, part 1: shared helpers, the list of engine modules, talking to the engine and the render registry. Glue only: every verdict, price and
   suggestion is the engine's answer (game.py and the modules it imports); the page never works out a box itself. */
(function () {
  "use strict";

  var A = window.FoodBankApp = {
    view: null,                // the last whole view the engine returned
    engine: null,
    renderers: [],             // functions each part registers; render() calls them all after every reply
    knownEarned: null,         // achievement ids earned in the last view (null until the first view, so loading never toasts)
    DIFF_GAME: "food-bank",
    STORE_KEY: "food-bank:state",
    BACKUP_KEY: "food-bank:state-backup",
    BEFORE_NEW_KEY: "food-bank:before-new",     // what was here when New Game was chosen
    ENGINE_MODULES: ["foods.py", "households.py", "weeks_1.py", "weeks_2.py", "weeks_3.py", "weeks_4.py", "weeks_5.py", "weeks_6.py",
      "weeks.py", "model.py", "state.py", "achievements.py", "goals.py", "hints.py", "voices.py", "info.py", "render.py", "view.py"]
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
  A.button = function (text, cls) {
    var b = A.el("button", cls || "", text);
    b.type = "button";
    return b;
  };
  A.money = function (n) { return "$" + n; };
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

  A.send = function (request) {
    if (!A.engine) return null;
    var result = JSON.parse(A.engine.handle(JSON.stringify(request)));
    if (result.error) { $("engine-status").textContent = "Something went wrong: " + result.error; return null; }
    A.view = result;
    A.lastAction = request.action;
    A.showToast("");
    A.render();
    if (request.action !== "open" && request.action !== "difficulty") {
      A.announce(result.message);
      A.persist();
    }
    return result;
  };
  A.go = A.send;
  A.toPanel = function (id) {
    var panel = $(id);
    if (panel.scrollIntoView && document.documentElement.getAttribute("data-layout") !== "pc") panel.scrollIntoView({ block: "start" });
    panel.focus({ preventScroll: true });
  };
})();
