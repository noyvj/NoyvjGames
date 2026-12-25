// The small bridge the ring tools share (pc-*.js and loop-*.js): loop_bridge.py calls window.loopRendered() after every
// redraw, the subscribers here read the chain through window.pyodide, and browser preferences live in localStorage.
(function () {
  "use strict";
  const subscribers = [];
  let queued = false;

  function run() {
    queued = false;
    subscribers.forEach((fn) => { try { fn(); } catch (e) { console.error(e); } });
  }

  function schedule() {
    if (!queued) { queued = true; setTimeout(run, 0); }
  }

  window.loopRendered = schedule;

  function call(name, ...args) {
    const py = window.pyodide;
    const fn = py && py.globals && py.globals.get(name);
    if (!fn) return null;
    try { return fn(...args); } finally { if (fn.destroy) fn.destroy(); }
  }

  window.LoopBus = {
    pc: window.NOYVJ_LAYOUT === "pc",
    // A narrow phone, or one turned sideways.
    phoneQuery: "(max-width: 640px), (orientation: landscape) and (max-height: 500px) and (max-width: 960px)",
    onRender(fn) { subscribers.push(fn); },
    // A one-finger flick across `target`: fn(-1) to the left, fn(1) to the right. Scrolling up and down is left alone.
    swipe(target, fn) {
      let from = null;
      target.addEventListener("pointerdown", (e) => { from = e.isPrimary ? [e.clientX, e.clientY, e.target] : null; });
      target.addEventListener("pointercancel", () => { from = null; });
      target.addEventListener("pointerup", (e) => {
        if (!from || !e.isPrimary) return;
        const dx = e.clientX - from[0];
        if (Math.abs(dx) >= 45 && Math.abs(dx) > 1.5 * Math.abs(e.clientY - from[1])) fn(dx < 0 ? -1 : 1, from[2]);
        from = null;
      });
    },
    refresh: schedule,
    call,
    read(name, ...args) {
      const text = call(name, ...args);
      return typeof text === "string" ? JSON.parse(text) : null;
    },
    load(key, fallback) {
      try {
        const value = JSON.parse(localStorage.getItem(key));
        return value === null || value === undefined ? fallback : value;
      } catch (e) { return fallback; }
    },
    store(key, value) {
      try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) { /* the choice lasts for this visit */ }
    },
    typing(event) {
      const t = event.target;
      return !!t && (/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName || "") || !!t.isContentEditable);
    },
    // Is the opening screen, the tutorial or a confirm dialog in the way?
    blocked() {
      const found = document.querySelectorAll("#opening-screen, #tutorial-overlay:not([hidden]), " +
        "#confirm-dialog-overlay:not([hidden]), .confirm-dialog-overlay, #kb-shortcuts-panel:not([hidden]), " +
        ".level-select, [aria-modal=true], #loop-sleep");
      return Array.prototype.some.call(found, (n) => n.getBoundingClientRect().width > 0);
    },
    el(tag, props, ...kids) {
      const node = document.createElement(tag);
      Object.entries(props || {}).forEach(([k, v]) => {
        if (v === undefined || v === null || v === false) return;
        if (k === "class") node.className = v;
        else if (k === "text") node.textContent = v;
        else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
        else node.setAttribute(k, v === true ? "" : v);
      });
      node.append(...kids.filter((kid) => kid !== null && kid !== undefined));
      return node;
    },
  };
})();
