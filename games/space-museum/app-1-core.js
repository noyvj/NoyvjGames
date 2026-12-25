/* Space Museum, part 1: shared helpers, the list of engine modules, talking to the engine and the render registry. Glue only: every rule, brief check and
   suggestion is the engine's answer (game.py and the modules it imports); the page never decides anything about the museum itself. */
(function () {
  "use strict";

  var A = window.SpaceMuseumApp = {
    view: null,                // the last whole view the engine returned
    engine: null,
    renderers: [],             // functions each part registers; render() calls them all after every reply
    selected: "",
    knownEarned: null,         // achievement ids earned in the last view (null until the first view, so loading never toasts)              // the object picked up in the tray or a slot (a page-only choice, never saved)
    DIFF_GAME: "space-museum",
    STORE_KEY: "space-museum:state",
    BACKUP_KEY: "space-museum:state-backup",
    BEFORE_NEW_KEY: "space-museum:before-new",     // what was here when New Game was chosen
    ENGINE_MODULES: ["catalogue.py", "briefs.py", "rooms_1.py", "rooms_2.py", "rooms_3.py", "rooms.py", "layout.py", "solver.py", "progress.py", "hints.py",
      "reader.py", "achievements.py", "state.py", "render.py", "info.py", "view.py"]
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

  A.objectById = function (id) {
    var list = A.view ? A.view.objects : [];
    for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
    return null;
  };

  /* A small faceted picture of one object, from the same shape table the room uses. */
  A.icon = function (obj) {
    var NS = "http://www.w3.org/2000/svg";
    var svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", "-20 -20 40 40");
    svg.setAttribute("class", "tray-icon size-" + obj.size);
    svg.setAttribute("aria-hidden", "true");
    var g = document.createElementNS(NS, "g");
    g.setAttribute("class", "obj th-" + obj.theme.toLowerCase());
    g.setAttribute("transform", "scale(" + ({ small: 0.75, medium: 0.98, large: 1.22 })[obj.size] + ")");
    var shape = A.view.shapes[obj.shape];
    ["obj-body", "obj-lit"].forEach(function (cls, i) {
      var p = document.createElementNS(NS, "polygon");
      p.setAttribute("class", cls);
      p.setAttribute("points", shape[i]);
      g.appendChild(p);
    });
    svg.appendChild(g);
    return svg;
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

  // These are the page talking to itself: they keep the message on screen. "read" may add arrivals, so it is saved.
  var QUIET = ["open", "difficulty", "catalogue", "extend", "read"];
  A.send = function (request) {
    if (!A.engine) return null;
    var before = A.view ? A.view.totals.lit + A.view.totals.arranged : null;
    var result = JSON.parse(A.engine.handle(JSON.stringify(request)));
    if (result.error) { $("engine-status").textContent = "Something went wrong: " + result.error; return null; }
    A.view = result;
    A.lastAction = request.action;
    var quiet = QUIET.indexOf(request.action) !== -1;
    if (!quiet || result.message) A.showToast(result.message);
    A.render();
    // shared/sfx-cues.js plays the "level complete" cue (only if sound is switched on) when a brief or arrangement is newly met.
    if (!quiet && request.action !== "reset" && before !== null && result.totals.lit + result.totals.arranged === before + 1) {
      document.dispatchEvent(new CustomEvent("noyvj-level-complete"));
    }
    if (!quiet || result.message) A.announce(result.message);
    if (!quiet || request.action === "read") A.persist();
    return result;
  };
})();
