/* Saboteur Puzzle, part 1: shared helpers, the list of engine modules, talking to the engine and the render registry. Glue only: every rule, check
   and hint is the engine's answer (game.py and the modules it imports). */
(function () {
  "use strict";

  var A = window.SaboteurPuzzleApp = {
    view: null,                // the last whole view the engine returned
    engine: null,
    renderers: [],             // functions each part registers; render() calls them all after every reply
    knownEarned: null,         // achievement ids earned in the last view (null until the first view, so loading never toasts)
    STORE_KEY: "saboteur-puzzle:state",
    BACKUP_KEY: "saboteur-puzzle:state-backup",
    BEFORE_NEW_KEY: "saboteur-puzzle:before-new",     // what was here when New Game was chosen
    SHARED_MODULES: ["seed.py"],
    ENGINE_MODULES: ["crew.py", "statements.py", "solver.py", "gen.py", "cases_1.py", "cases_2.py", "cases_3.py", "cases_4.py", "cases_5.py", "casetext.py", "cases.py", "notebook.py", "hints.py", "crewfiles.py", "achievements.py", "render.py", "rules.py", "info.py"]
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
  A.button = function (cls, text, attrs) {
    var b = A.el("button", cls, text);
    b.type = "button";
    Object.keys(attrs || {}).forEach(function (k) { b.setAttribute(k, attrs[k]); });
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
  /* Rebuild a node's children only when what they show has changed. The focused control is found again by its data-key, so a keyboard player
     keeps their place when a mark redraws the sheet. */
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

  A.persist = function () {
    try {
      var proxy = A.engine.getState();
      var obj = proxy.toJs({ dict_converter: Object.fromEntries });
      if (proxy.destroy) proxy.destroy();
      A.lsSet(A.STORE_KEY, JSON.stringify(obj));
    } catch (e) { /* the save widget keeps the real copy */ }
  };

  A.level = function () { return window.NoyvjDifficulty ? window.NoyvjDifficulty.get("saboteur-puzzle") : "normal"; };

  A.send = function (request) {
    if (!A.engine) return null;
    request.level = A.level();
    var result = JSON.parse(A.engine.handle(JSON.stringify(request)));
    if (result.error) { $("engine-status").textContent = "Something went wrong: " + result.error; return null; }
    A.view = result;
    A.lastAction = request.action;
    A.showToast("");
    A.render();
    if (request.action !== "open") {
      if (result.message) A.announce(result.message);
      A.persist();
    }
    return result;
  };
})();
