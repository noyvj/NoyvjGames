/* Orbital Postmaster, part 1: shared helpers, the list of engine modules, talking to the engine and the render registry. Glue only: every rule and every
   judgement is the engine's answer (game.py and the modules it imports). */
(function () {
  "use strict";

  var A = window.OrbitalPostmasterApp = {
    view: null,                // the last whole view the engine returned
    engine: null,
    renderers: [],             // functions each part registers; render() calls them all after every reply
    knownEarned: null,         // achievement ids earned in the last view (null until the first view, so loading never toasts)
    unlocked: [],              // labels unlocked by the last reply
    STORE_KEY: "orbital-postmaster:state",
    BACKUP_KEY: "orbital-postmaster:state-backup",
    BEFORE_NEW_KEY: "orbital-postmaster:before-new",     // what was here when New Game was chosen
    LEVEL_KEY: "orbital-postmaster-difficulty",          // the chosen difficulty: a per-browser choice, never part of a save
    ENGINE_MODULES: ["network.py", "sim.py", "solver.py", "../../shared/seed.py", "maker.py", "rounds.py", "art.py", "achievements.py",
      "info.py", "hints.py", "state.py", "view.py"]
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
  A.button = function (cls, text, testid) {
    var node = A.el("button", cls, text);
    node.type = "button";
    if (testid) node.setAttribute("data-testid", testid);
    return node;
  };
  A.art = function (tag, cls, svg) {
    var node = A.el(tag, cls);
    node.innerHTML = svg;      // engine-built SVG only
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
    A.lastAction = request.action;
    A.render();
    var quiet = request.action === "open";
    // Only achievements go to the toast: every other answer is shown beside the chart.
    var toast = A.unlocked.length ? "Achievement unlocked: " + A.unlocked.join(", ") + "." : "";
    if (request.action === "start" && !result.ok) toast = result.message;
    if (result.replay) A.startReplay(result.replay);
    if (!quiet) A.showToast(toast);
    if (!quiet) A.announce([result.message, toast].filter(Boolean).join(" "));
    if (!quiet) A.persist();
    return result;
  };
})();
