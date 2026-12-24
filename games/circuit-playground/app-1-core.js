/* Circuit Playground, part 1: shared helpers, the list of engine modules, talking to the engine and the render registry. Glue only: every
   volt, amp, word and check is the engine's answer (game.py and the modules it imports); the page works nothing out. */
(function () {
  "use strict";

  var A = window.CircuitApp = {
    view: null,                // the last whole view the engine returned
    engine: null,
    renderers: [],             // functions each part registers; render() calls them all after every reply
    knownEarned: null,         // achievement ids earned in the last view (null until the first view, so loading never toasts)
    selected: null,            // the space whose part card is shown (or an empty space chosen for the next part)
    from: null,                // the end a wire is being drawn from
    moving: null,              // the space of the part being moved
    STORE_KEY: "circuit-playground:state",
    BACKUP_KEY: "circuit-playground:state-backup",
    ENGINE_MODULES: ["parts.py", "board.py", "solver.py", "readings.py", "symbols.py", "render.py", "drawer.py", "state.py", "topology.py", "checks.py",
                     "jobs_1.py", "jobs_2.py", "jobs_3.py", "jobs.py", "discoveries.py", "hints.py", "goals.py", "wall.py", "info.py", "achievements.py", "watch.py", "view.py"]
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
  A.sound = function (name) { if (window.NoyvjSfx) window.NoyvjSfx.play(name); };     // off until the player turns sound on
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
    if (result.placed !== undefined) A.selected = result.placed;
    A.showToast(!result.ok ? result.message : (result.news || []).join(" "));
    if ((result.news || []).some(function (n) { return n.indexOf("Job done") === 0; })) A.sound("success");
    A.render();
    if (request.action !== "open" && request.action !== "layout" && result.message) A.announce(result.message);
    if (request.action !== "open" && request.action !== "layout") A.persist();
    return result;
  };
})();
