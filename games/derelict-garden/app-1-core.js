/* Derelict Garden, part 1: shared helpers, the list of engine modules, talking to the engine and the render registry. Glue only: every need, growth step
   and hint is the engine's answer (game.py and the modules it imports); the page never judges a square itself. */
(function () {
  "use strict";

  var A = window.DerelictGardenApp = {
    view: null,                // the last whole view the engine returned
    engine: null,
    renderers: [],             // functions each part registers; render() calls them all after every reply
    knownEarned: null,         // achievement ids earned in the last view (null until the first view, so loading never toasts)
    STORE_KEY: "derelict-garden:state",
    BACKUP_KEY: "derelict-garden:state-backup",
    BEFORE_NEW_KEY: "derelict-garden:before-new",     // what was here when New Game was chosen
    ENGINE_MODULES: ["plants_real.py", "plants_ship.py", "plants.py", "rules.py", "sections_1.py", "sections_2.py", "sections_3.py", "sections.py",
                     "render.py", "achievements.py", "hints.py", "info.py", "state.py", "view.py"]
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
  /* A picture made by render.py (never from typed text). */
  A.picture = function (svg, cls) {
    var span = A.el("span", cls || "art");
    span.innerHTML = svg;
    return span;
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
    var before = A.view;
    if (result.book === undefined && before && before.book) result.book = null;      // the book is only sent when asked for
    A.view = result;
    A.lastAction = request.action;
    A.showToast("");
    A.render();
    if (request.action !== "open" && request.action !== "book") {
      A.announce([result.message, result.said].filter(Boolean).join(" "));
      A.persist();
      // An open Greenhouse Book is kept up to date.
      if (!$("book-panel").hidden) A.send({ action: "book" });
    }
    return result;
  };
})();
