/* Material Match, part 1: shared helpers, the list of engine files, talking to the engine and the render registry. Glue
   only: every figure and every verdict is the engine's answer (game.py and the modules it imports). */
(function () {
  "use strict";

  var A = window.MaterialMatchApp = {
    view: null,                // the last whole view the engine returned
    catalog: null,             // every figure with its source, sent once with "open"
    knownEarned: null,         // achievement ids already seen, so only new ones are announced
    about: null,               // the About panel's content, fetched the first time it is opened
    engine: null,
    renderers: [],             // functions each part registers; render() calls them all after every reply
    STORE_KEY: "material-match:state",
    BACKUP_KEY: "material-match:state-backup",
    BEFORE_NEW_KEY: "material-match:before-new",     // what was here when New Game was chosen
    ENGINE_MODULES: ["materials.json", "materials.py", "rules.py", "check.py", "brief_kit.py", "briefs_c1.py", "briefs_c2.py", "briefs_c3.py", "briefs_c4.py", "briefs_c5.py", "briefs.py", "hints.py", "render.py", "extras.py", "achievements.py",
      "shelf.py", "views.py", "info.py"]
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
  A.button = function (cls, text, onClick) {
    var b = A.el("button", cls, text);
    b.type = "button";
    if (onClick) b.addEventListener("click", onClick);
    return b;
  };
  /* The engine's own SVG strings (render.py): never anything a player or a page typed. */
  A.svg = function (markup) {
    var holder = A.el("span", "art");
    holder.innerHTML = markup;
    return holder;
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
  A.bumpStat = function (id, value) {
    var node = $(id);
    var next = String(value);
    if (node.textContent === next) return;
    var had = node.dataset.seen === "1";
    node.textContent = next;
    node.dataset.seen = "1";
    if (had) {
      node.classList.remove("bump");
      void node.offsetWidth;
      node.classList.add("bump");
    }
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
    if (result.catalog) A.catalog = result.catalog;
    if (result.about) A.about = result.about;
    A.view = result;
    A.showToast("");
    A.render();
    if (request.action !== "open" && result.message) A.announce(result.message);
    if (request.action !== "open" && request.action !== "about" && request.action !== "difficulty") A.persist();
    return result;
  };
})();
