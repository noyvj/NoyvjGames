/* R4-DRPC: what the Desktop tools share: the game's numbers, redraws, and a few element helpers. */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc") return;

  const redrawFns = [];
  let queued = false;

  const desk = (window.DriftDesk = {
    el(tag, attrs, ...children) {
      const node = document.createElement(tag);
      for (const [key, value] of Object.entries(attrs || {})) {
        if (key === "text") node.textContent = value;
        else node.setAttribute(key, value);
      }
      node.append(...children);
      return node;
    },
    /** The game's numbers (drift_desktop.desk_json), or null until Python is running. */
    data() {
      try {
        const fn = window.pyodide && window.pyodide.globals.get("desk_json");
        if (!fn) return null;
        const out = JSON.parse(fn());
        if (fn.destroy) fn.destroy();
        return out;
      } catch (e) {
        return null;
      }
    },
    /** Runs fn after every redraw of the game, and once the numbers are first there. */
    onRedraw(fn) {
      redrawFns.push(fn);
      if (desk.data()) fn();
    },
    typing: (target) => !!(target && target.closest && target.closest("input, textarea, select, [contenteditable=true]")),
    signed: (n, unit) => (n > 0 ? "+" : "") + (Math.round(n * 10) / 10) + (unit || ""),
    plural: (n, one, many) => `${n} ${n === 1 ? one : many || one + "s"}`,
  });

  function redraw() {
    if (queued) return;
    queued = true;
    setTimeout(() => { queued = false; redrawFns.forEach((fn) => fn()); }, 0);
  }
  document.addEventListener("drift-redraw", redraw);
  const ready = setInterval(() => {
    if (!desk.data()) return;
    clearInterval(ready);
    redraw();
  }, 300);
})();
