/* Housing Board, part 1: shared helpers, the list of engine modules, talking to the engine and the render registry. Glue only: every verdict, fit and
   suggestion is the engine's answer (game.py and the modules it imports); the page never judges a plan itself. */
(function () {
  "use strict";

  var A = window.HousingBoardApp = {
    view: null,                // the last whole view the engine returned
    engine: null,
    renderers: [],             // functions each part registers; render() calls them all after every reply
    knownEarned: null,         // achievement ids earned in the last view (null until the first view, so loading never toasts)
    DIFF_GAME: "housing-board",
    STORE_KEY: "housing-board:state",
    BACKUP_KEY: "housing-board:state-backup",
    BEFORE_NEW_KEY: "housing-board:before-new",     // what was here when New Game was chosen
    selected: "",              // the household chosen from the list, waiting for a home
    ENGINE_MODULES: ["people.py", "homes.py", "voices.py", "rules.py", "rounds_1.py", "rounds_2.py", "rounds_3.py", "rounds_4.py", "rounds_5.py",
      "rounds.py", "art.py", "hints.py", "achievements.py", "goals.py", "info.py", "state.py", "view.py"]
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
  A.toTable = function () {
    var panel = $("table-panel");
    if (panel.scrollIntoView && document.documentElement.getAttribute("data-layout") !== "pc") panel.scrollIntoView({ block: "start" });
    panel.focus({ preventScroll: true });
  };
})();
