/*
 * Shared watch mode (planning/TODO.md QI-56): a city or sim game plays a COPY of your game slowly, for a
 * second screen. All game logic stays in the game's Python; this is the button, the bar, the pace, the
 * stopping and the input guard.
 *
 * Adopting it in a game:
 *   1. A button:  <button type="button" data-watch-toggle>Watch mode</button>
 *   2. One tag, after the game's save widget and sandbox:
 *        <script src="../../shared/watch-mode.js" data-game-id="continuum" data-seconds="6"></script>
 *      A game run by shared/time-controls.js adds data-time="true": the clock runs at 1x while watching and the
 *      player's own pause and speed come back on stopping.
 *   3. Python: watch_start() -> True when watching, watch_step() -> a short line for the bar,
 *      watch_stop(), watch_is_active().
 *
 * The rules the GAME must keep (tested in every adopting game): watching never changes the real game; a
 * save, autosave or leaderboard read while watching gets the real game; nothing is earned or written to
 * storage; loading a save ends watching. Nothing here stores anything.
 *
 * Stopping is instant: the Stop button, the Watch button again, or Escape. While watching, the game's own
 * buttons and keys are held back (they would only change the throwaway copy); put data-watch-allow on a
 * control or container that must keep working (camera buttons, the save box). Links are never held back.
 * Reduced motion (the system setting or the game's own) makes the default pace half as fast, and the bar
 * itself never animates. A hidden tab takes no steps.
 *
 * API (window.NoyvjWatch): start(), stop(), toggle(), active(), step(), setSeconds(n), seconds().
 */
(function (root) {
  "use strict";
  if (root.NoyvjWatch) return;

  var doc = root.document;
  var script = doc.currentScript;
  var data = (script && script.dataset) || {};
  var gameId = data.gameId || "game";
  var base = Number(data.seconds) > 0 ? Number(data.seconds) : 6;
  var PACES = [["Slow", 1], ["Slower", 2], ["Slowest", 5]];
  var ALLOW = "#noyvj-watch-bar, [data-watch-toggle], [data-watch-allow], [data-strategy-toggle], #noyvj-strategy, " +
    "#save-widget, #confirm-dialog-overlay, #tutorial-overlay, a[href], summary";

  var on = false;
  var multiplier = null; // null = not chosen: 1, or 2 under reduced motion
  var timer = null;
  var poll = null;
  var bar = null;
  var line = null;
  var live = null;
  var select = null;
  var clockWas = null; // the player's own pause and speed, while the watched copy runs at 1x

  function reducedMotion() {
    var html = doc.documentElement;
    if (html.classList.contains("reduce-motion") || html.getAttribute("data-reduced-motion") === "true") return true;
    try { return root.matchMedia("(prefers-reduced-motion: reduce)").matches; } catch (e) { return false; }
  }

  function seconds() {
    return base * (multiplier === null ? (reducedMotion() ? 2 : 1) : multiplier);
  }

  function py(name) {
    var fn = null;
    try {
      fn = root.pyodide && root.pyodide.globals ? root.pyodide.globals.get(name) : null;
      if (!fn) return { ok: false };
      return { ok: true, value: fn() };
    } catch (e) {
      if (root.console) root.console.error("watch-mode: " + name + " failed", e);
      return { ok: false, error: e };
    } finally {
      if (fn && fn.destroy) fn.destroy();
    }
  }

  function say(text) {
    if (!live) return;
    live.textContent = "";
    root.setTimeout(function () { live.textContent = text; }, 30);
  }

  function el(tag, cls, text) {
    var node = doc.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    return node;
  }

  function build() {
    if (bar) return;
    var style = el("style");
    style.textContent =
      "#noyvj-watch-bar{position:fixed;top:0;left:0;right:0;z-index:2147483000;display:flex;flex-wrap:wrap;gap:6px 10px;" +
      "align-items:center;justify-content:center;padding:8px 10px;background:#14171f;color:#f2f4f8;border-bottom:3px dashed #e0c24c;" +
      "font:14px/1.35 system-ui,sans-serif;box-sizing:border-box;max-height:45vh;overflow:auto}" +
      "#noyvj-watch-bar[hidden]{display:none!important}" +
      "#noyvj-watch-bar p{margin:0;flex:1 1 220px;min-width:0;overflow-wrap:anywhere}" +
      "#noyvj-watch-bar .nw-line{display:block;color:#c6ccd8;font-size:12px}" +
      "#noyvj-watch-bar button,#noyvj-watch-bar select{min-height:44px;min-width:44px;margin:0;padding:6px 14px;font:inherit;" +
      "color:#14171f;background:#f2f4f8;border:2px solid #f2f4f8;border-radius:8px;cursor:pointer}" +
      "#noyvj-watch-bar button{font-weight:700}" +
      "#noyvj-watch-bar .nw-live{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}";
    doc.head.appendChild(style);
    bar = el("div");
    bar.id = "noyvj-watch-bar";
    bar.hidden = true;
    bar.setAttribute("role", "region");
    bar.setAttribute("aria-label", "Watch mode");
    var text = el("p");
    text.appendChild(el("strong", "", "Watching a copy of your game. Nothing is saved."));
    line = el("span", "nw-line");
    text.appendChild(line);
    var label = el("label");
    label.appendChild(doc.createTextNode("Pace "));
    select = el("select");
    PACES.forEach(function (pace) {
      var option = el("option", "", pace[0]);
      option.value = String(pace[1]);
      select.appendChild(option);
    });
    select.addEventListener("change", function () { api.setSeconds(base * Number(select.value)); });
    label.appendChild(select);
    var stopButton = el("button", "nw-stop", "Stop watching");
    stopButton.type = "button";
    stopButton.addEventListener("click", function () { api.stop(); });
    live = el("span", "nw-live");
    live.setAttribute("role", "status");
    live.setAttribute("aria-live", "polite");
    bar.appendChild(text);
    bar.appendChild(label);
    bar.appendChild(stopButton);
    bar.appendChild(live);
    (doc.body || doc.documentElement).appendChild(bar);
  }

  function paintToggles() {
    var nodes = doc.querySelectorAll("[data-watch-toggle]");
    for (var i = 0; i < nodes.length; i += 1) {
      var node = nodes[i];
      if (!node.getAttribute("data-watch-label")) node.setAttribute("data-watch-label", (node.textContent || "").trim() || "Watch mode");
      node.textContent = on ? "Stop watching" : node.getAttribute("data-watch-label");
      node.setAttribute("aria-pressed", on ? "true" : "false");
    }
  }

  function setStatus(text) {
    var nodes = doc.querySelectorAll("[data-watch-status]");
    for (var i = 0; i < nodes.length; i += 1) nodes[i].textContent = text;
  }

  function clock() {
    return data.time && root.NoyvjTime && root.NoyvjTime.get ? root.NoyvjTime.get(gameId) : null;
  }

  function runClock() {
    var controller = clock();
    if (!controller) return;
    clockWas = { paused: controller.paused, speed: controller.speed };
    controller.setSpeed(1);
  }

  function restoreClock() {
    var controller = clock();
    if (controller && clockWas) {
      controller.setSpeed(clockWas.speed);
      if (clockWas.paused) controller.pause();
    }
    clockWas = null;
  }

  function schedule() {
    if (timer !== null) root.clearInterval(timer);
    timer = on ? root.setInterval(function () { if (!doc.hidden) api.step(); }, seconds() * 1000) : null;
  }

  function guard(event) {
    if (!on || !event.isTrusted) return;
    var target = event.target;
    if (target && target.closest && target.closest(ALLOW)) return;
    if (event.type === "click" && !(target && target.closest && target.closest("button, input, select, textarea, label, [role='button'], [role='tab']"))) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    if (line) line.textContent = "Stop watching to play.";
    say("Stop watching to play.");
  }

  function keys(event) {
    if (!on) return;
    if (event.key === "Escape") { event.preventDefault(); event.stopImmediatePropagation(); api.stop(); return; }
    var target = event.target;
    if (event.key === "Tab" || event.ctrlKey || event.metaKey || event.altKey) return;
    if (target && target.closest && target.closest(ALLOW)) return;
    event.stopImmediatePropagation(); // the game's own shortcuts wait; the browser still scrolls
  }

  function off(announce) {
    on = false;
    restoreClock();
    if (timer !== null) { root.clearInterval(timer); timer = null; }
    if (poll !== null) { root.clearInterval(poll); poll = null; }
    bar.hidden = true;
    doc.documentElement.removeAttribute("data-watching");
    doc.body.style.paddingTop = "";
    paintToggles();
    setStatus("");
    if (announce) say(announce);
    try { doc.dispatchEvent(new root.CustomEvent("noyvj-watch-change", { detail: { active: false, gameId: gameId } })); } catch (e) { /* old browser */ }
  }

  var api = {
    start: function () {
      if (on) return true;
      build();
      var started = py("watch_start");
      if (!started.ok || !started.value) {
        setStatus(started.ok ? "Watch mode cannot start right now." : "The game is still loading. Try again in a moment.");
        return false;
      }
      on = true;
      runClock();
      if (root.NoyvjSandbox) root.NoyvjSandbox.sync();
      select.value = String(multiplier === null ? (reducedMotion() ? 2 : 1) : multiplier);
      line.textContent = "The caretaker makes a move every few seconds. Escape stops.";
      bar.hidden = false;
      doc.documentElement.setAttribute("data-watching", "true");
      doc.body.style.paddingTop = bar.offsetHeight + "px";
      paintToggles();
      setStatus("Watching. Nothing is saved.");
      say("Watch mode on. A copy of your game is playing itself. Nothing is saved. Press Escape to stop.");
      schedule();
      // A loaded save, a new game or the sandbox ends watching from the game's side: notice it.
      poll = root.setInterval(function () {
        var active = py("watch_is_active");
        if (on && active.ok && !active.value) off("Watch mode ended.");
      }, 500);
      try { doc.dispatchEvent(new root.CustomEvent("noyvj-watch-change", { detail: { active: true, gameId: gameId } })); } catch (e) { /* old browser */ }
      return true;
    },
    stop: function () {
      if (!on) return true;
      var stopped = py("watch_stop");
      off("Watch mode off. Your own game is back, unchanged.");
      return stopped.ok;
    },
    toggle: function () { return on ? api.stop() : api.start(); },
    active: function () { return on; },
    step: function () {
      if (!on) return false;
      var result = py("watch_step");
      if (!result.ok) { api.stop(); setStatus("Watch mode stopped after an error. Your own game is unchanged."); return false; }
      if (result.value) line.textContent = String(result.value);
      return true;
    },
    setSeconds: function (n) {
      n = Number(n);
      if (!(n > 0)) return false;
      multiplier = n / base;
      schedule();
      return true;
    },
    seconds: seconds,
  };
  root.NoyvjWatch = api;

  doc.addEventListener("click", function (event) {
    var toggle = event.target && event.target.closest && event.target.closest("[data-watch-toggle]");
    if (toggle) { event.preventDefault(); api.toggle(); }
  });
  ["click", "change", "input", "submit"].forEach(function (type) { root.addEventListener(type, guard, true); });
  root.addEventListener("keydown", keys, true);
})(window);
