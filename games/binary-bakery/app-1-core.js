/* Binary Bakery, part 1: shared helpers, the list of engine modules, talking to the engine and the render registry. Glue only: every rule, every sum and
   every judgement is the engine's answer (game.py and the modules it imports). */
(function () {
  "use strict";

  var A = window.BinaryBakeryApp = {
    view: null,                // the last whole view the engine returned
    engine: null,
    renderers: [],             // functions each part registers; render() calls them all after every reply
    knownEarned: null,         // achievement ids earned in the last view (null until the first view, so loading never toasts)
    unlocked: [],              // labels unlocked by the last reply
    STORE_KEY: "binary-bakery:state",
    BACKUP_KEY: "binary-bakery:state-backup",
    BEFORE_NEW_KEY: "binary-bakery:before-new",     // what was here when New Game was chosen
    ENGINE_MODULES: ["bits.py", "slips.py", "orders_1.py", "orders_2.py", "orders_3.py", "orders_4.py", "orders_5.py", "orders_6.py", "orders.py", "solver.py", "customers.py", "../../shared/seed.py", "practice.py", "info.py", "bakebook.py", "render.py",
                     "render_bakes.py", "hints.py", "achievements.py", "state.py", "view.py"]
  };

  var $ = A.$ = function (id) { return document.getElementById(id); };
  A.lsGet = function (k) { try { return localStorage.getItem(k); } catch (e) { return null; } };
  A.lsSet = function (k, v) { try { localStorage.setItem(k, v); } catch (e) { /* convenience only */ } };
  A.setText = function (node, text) { text = String(text); if (node.textContent !== text) node.textContent = text; };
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

  A.send = function (request) {
    if (!A.engine) return null;
    var result = JSON.parse(A.engine.handle(JSON.stringify(request)));
    if (result.error) { $("engine-status").textContent = "Something went wrong: " + result.error; return null; }
    A.view = result;
    A.unlocked = [];
    A.render();
    var quiet = request.action === "open" || request.action === "difficulty";
    // A flip is heard from the switch itself (its pressed state and label), so only a change the screen reader would miss is announced or shown.
    var parts = !quiet && (request.action !== "flip" || !result.ok) && result.message ? [result.message] : [];
    if (A.unlocked.length) parts.push("Achievement unlocked: " + A.unlocked.join(", ") + ".");
    A.showToast(parts.join(" "));
    A.announce(parts.join(" "));
    if (!quiet) A.persist();
    return result;
  };
})();
