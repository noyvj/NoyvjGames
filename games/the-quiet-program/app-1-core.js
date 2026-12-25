/* The Quiet Program, part 1: shared helpers, the list of engine modules, talking to the engine and the render registry. Glue only: every beat, fault,
   suggestion and "can this still deliver" is the engine's answer (game.py and the modules it imports); the page never moves a message by its own rules. */
(function () {
  "use strict";

  var A = window.QuietProgramApp = {
    view: null,                // the last whole view the engine returned
    engine: null,
    renderers: [],             // functions each part registers; render() calls them all after every reply
    knownEarned: null,         // achievement ids earned in the last view (null until the first view, so loading never toasts)
    STORE_KEY: "the-quiet-program:state",
    BACKUP_KEY: "the-quiet-program:state-backup",
    BEFORE_NEW_KEY: "the-quiet-program:before-new",     // what was here when New Game was chosen
    ENGINE_MODULES: ["net.py", "wick.py", "plan.py", "solver.py", "evenings_1.py", "evenings_2.py", "evenings_3.py", "evenings_4.py",
      "evenings_5.py", "evenings.py", "fragments.py", "story.py", "achievements.py", "goals.py", "render.py", "hints.py", "info.py", "view.py"]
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
  A.button = function (text, onClick, testid, cls) {
    var b = A.el("button", cls, text);
    b.type = "button";
    if (testid) b.setAttribute("data-testid", testid);
    b.addEventListener("click", onClick);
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
  /* Rebuild a node's children only when what they show has changed. A button that had focus gets it back (found again by its test id). */
  A.changed = function (node, sig) {
    if (node.dataset.sig === sig) return false;
    var active = document.activeElement;
    if (active && node.contains(active)) A.refocus = active.getAttribute("data-testid");
    node.dataset.sig = sig;
    node.textContent = "";
    return true;
  };

  A.render = function () {
    A.renderers.forEach(function (fn) { fn(); });
    if (A.refocus) {
      var again = document.querySelector('[data-testid="' + A.refocus + '"]');
      A.refocus = null;
      if (again && !again.hidden && !again.disabled) again.focus({ preventScroll: true });
      else $("send-button").focus({ preventScroll: true });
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
