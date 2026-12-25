/* Glitch Hunter, part 1: shared helpers, the list of engine modules, talking to the engine and the render registry. Glue only: every rule, glitch and
   hint is the engine's answer (game.py and the modules it imports); the page never judges a square itself. */
(function () {
  "use strict";

  var A = window.GlitchHunterApp = {
    view: null,                // the last whole view the engine returned
    engine: null,
    renderers: [],             // functions each part registers; render() calls them all after every reply
    knownEarned: null,         // achievement ids earned in the last view (null until the first view, so loading never toasts)
    STORE_KEY: "glitch-hunter:state",
    BACKUP_KEY: "glitch-hunter:state-backup",
    BEFORE_NEW_KEY: "glitch-hunter:before-new",     // what was here when New Game was chosen
    ENGINE_MODULES: ["quirks.py", "rules.py", "rooms_1.py", "rooms_2.py", "rooms_3.py", "rooms.py", "render.py", "achievements.py", "hints.py",
                     "info.py", "state.py", "view.py"]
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
  A.sound = function (name) { if (window.NoyvjSfx) window.NoyvjSfx.play(name); };
  A.askThen = function (id, message, confirmLabel, go) {
    if (window.ConfirmDialog) window.ConfirmDialog.ask({ id: id, message: message, confirmLabel: confirmLabel, allowSkip: false, onConfirm: go });
    else go();
  };
  A.wirePanelToggle = function (buttonId, panelId) {
    $(buttonId).addEventListener("click", function () {
      $(panelId).hidden = !$(panelId).hidden;
      $(buttonId).setAttribute("aria-expanded", String(!$(panelId).hidden));
      if (!$(panelId).hidden && panelId === "log-panel") A.send({ action: "log" });
    });
  };
  /* Rebuild a node's children only when what they show has changed, so focus, scroll and open folds are left alone. */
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
    if (request.action !== "open" && request.action !== "log" && request.action !== "difficulty") {
      if (request.action !== "replay") {
        A.announce(result.message);
        A.persist();
        // An open Glitch Log is kept up to date.
        if (!$("log-panel").hidden && result.stamp && result.stamp.some(function (s) { return s.new; })) A.send({ action: "log" });
      }
    }
    return result;
  };

  /* A replay clip: the frames render.py drew, one per move. It steps by hand, and plays by itself only when that effect is on. */
  A.clip = function (holder, frames, label) {
    if (holder.stopClip) holder.stopClip();
    holder.textContent = "";
    holder.hidden = false;
    var picture = A.el("div", "clip-picture");
    var text = A.el("p", "note clip-text");
    var row = A.el("div", "nav-row");
    var back = A.el("button", null, "Back a move"), play = A.el("button", null, "Play"), next = A.el("button", null, "Next move");
    var close = A.el("button", null, "Close clip");
    [back, play, next, close].forEach(function (b) { b.type = "button"; row.appendChild(b); });
    holder.setAttribute("role", "group");
    holder.setAttribute("aria-label", label);
    holder.appendChild(picture);
    holder.appendChild(text);
    holder.appendChild(row);
    var at = 0, timer = null;
    function show(n) {
      at = Math.max(0, Math.min(frames.length - 1, n));
      picture.innerHTML = frames[at].svg;     // drawn by render.py, never from typed text
      text.textContent = frames[at].text;
    }
    function stop() { if (timer) { clearInterval(timer); timer = null; } play.textContent = "Play"; }
    function start() {
      stop();
      if (at >= frames.length - 1) show(0);
      play.textContent = "Pause";
      timer = setInterval(function () {
        if (!holder.isConnected || holder.hidden || at >= frames.length - 1) { stop(); return; }
        show(at + 1);
      }, 550);
    }
    back.addEventListener("click", function () { stop(); show(at - 1); });
    next.addEventListener("click", function () { stop(); show(at + 1); });
    play.addEventListener("click", function () { if (timer) stop(); else start(); });
    close.addEventListener("click", function () { stop(); holder.hidden = true; holder.textContent = ""; });
    holder.stopClip = stop;
    var root = document.documentElement;
    if (root.getAttribute("data-autoplay") !== "off" && root.getAttribute("data-reduced-motion") !== "true") { show(0); start(); }
    else show(frames.length - 1);
  };
})();
