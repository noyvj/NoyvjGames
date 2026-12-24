/* Undersleep, part 1: shared helpers, the list of engine modules, talking to the engine and the render registry. Glue only: every rule,
   number and line of text is the engine's answer (game.py and the modules it imports). */
(function () {
  "use strict";

  var A = window.UndersleepApp = {
    view: null,
    engine: null,
    renderers: [],
    selected: null,            // the plan index of the block in hand
    afterSend: [],             // f(request, result, previous view): features that react to what just changed
    want: {},                  // extra parts of the view a feature asks for (only what is on screen is worked out)
    STORE_KEY: "undersleep:state",
    BACKUP_KEY: "undersleep:state-backup",
    BEFORE_NEW_KEY: "undersleep:before-new",
    SHARED_MODULES: [],
    ENGINE_MODULES: ["curve.py", "blocks.py", "schedule.py", "sim.py", "people.py", "world.py", "runs.py", "debrief.py", "day.py", "events_1.py", "events_2.py", "events.py", "shop.py", "achievements.py", "hints.py", "info.py", "modes.py", "threads_1.py", "threads_2.py", "story.py", "personal.py", "cards.py", "week.py", "blockjobs.py", "rooms.py", "compare.py", "slots.py", "receipts.py", "undo.py", "render.py", "art.py", "view.py"]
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
  A.button = function (cls, text, key, click) {
    var b = A.el("button", cls, text);
    b.type = "button";
    if (key) b.setAttribute("data-key", key);
    if (click) b.addEventListener("click", click);
    return b;
  };
  /* The engine draws SVG as text; it only ever holds the engine's own shapes and escaped names. */
  A.svg = function (node, markup) {
    if (node.dataset.svg === markup) return;
    node.dataset.svg = markup;
    node.innerHTML = markup;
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
  /* Rebuild a node's children only when what they show has changed. The focused control is found again by its data-key, so a keyboard
     player keeps their place when a press redraws a list. */
  A.changed = function (node, sig) {
    if (node.dataset.sig === sig) return false;
    node.dataset.sig = sig;
    var active = document.activeElement;
    A.refocus = active && node.contains(active) ? active.getAttribute("data-key") : null;
    node.textContent = "";
    return true;
  };
  A.restoreFocus = function (node) {
    if (!A.refocus) return;
    var again = node.querySelector('[data-key="' + A.refocus + '"]');
    A.refocus = null;
    if (again) again.focus();
  };

  A.render = function () { A.renderers.forEach(function (fn) { fn(); }); };

  A.stateText = function () {
    var proxy = A.engine.getState();
    var obj = proxy.toJs({ dict_converter: Object.fromEntries });
    if (proxy.destroy) proxy.destroy();
    return JSON.stringify(obj);
  };
  A.persist = function () {
    try { A.lsSet(A.STORE_KEY, A.stateText()); } catch (e) { /* the save widget keeps the real copy */ }
  };

  A.level = function () { return window.NoyvjDifficulty ? window.NoyvjDifficulty.get("undersleep") : "normal"; };

  A.send = function (request) {
    if (!A.engine) return null;
    request.level = A.level();
    request.want = Object.keys(A.want).filter(function (k) { return A.want[k]; });
    if (A.selected !== null && request.selected === undefined) request.selected = A.selected;
    var result = JSON.parse(A.engine.handle(JSON.stringify(request)));
    if (result.error) { $("engine-status").textContent = "Something went wrong: " + result.error; return null; }
    var previous = A.view;
    A.view = result;
    A.lastAction = request.action;
    A.showToast("");
    A.render();
    if (request.action !== "open") {
      if (result.message) {
        A.announce(result.message);
        if (!result.ok || request.action === "buy") A.showToast(result.message);
      }
      A.persist();
    }
    A.afterSend.forEach(function (fn) { fn(request, result, previous); });
    return result;
  };
})();
