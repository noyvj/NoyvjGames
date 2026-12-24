/* Canopy Desktop tools, shared base (loaded by pc.js, never on the Classic page). It waits until the game has
   drawn its grid, then runs each tool's setup, and tells them when the forest has been redrawn. */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc") return;

  const setups = [];
  const renderers = [];
  let ready = false;

  const grid = () => document.getElementById("plot-grid");
  const tile = (index) => document.getElementById("plot-" + index);
  function indexOf(el) {
    const t = el && el.closest ? el.closest("#plot-grid > .plot-tile") : null;
    const m = t && /^plot-(\d+)$/.exec(t.id);
    return m ? parseInt(m[1], 10) : null;
  }
  const cols = () => parseInt(grid().getAttribute("data-cols"), 10) || 6;

  /* Calls a Python function of the game; a missing one is null. */
  function call(name, ...args) {
    const fn = window.pyodide && window.pyodide.globals.get(name);
    if (!fn) return null;
    const out = fn(...args);
    if (fn.destroy) fn.destroy();
    return out;
  }
  function json(name, ...args) {
    const text = call(name, ...args);
    return text ? JSON.parse(text) : null;
  }
  const redraw = () => call("render");

  const typing = (target) => /^(INPUT|TEXTAREA|SELECT)$/.test((target && target.tagName) || "") || !!(target && target.isContentEditable);
  const MODALS = "#opening-screen, #confirm-dialog-overlay:not([hidden]), #tutorial-overlay:not([hidden]), " +
    "#kb-shortcuts-panel:not([hidden]), #level-select:not([hidden]), .pc-window-frame:not([hidden])";
  const modalOpen = () => [...document.querySelectorAll(MODALS)].some((n) => n.getBoundingClientRect().width > 0);

  /* Puts the keyboard cursor on a plot (selected, focused) without the side effects of a click. */
  function goTo(index) {
    if (!call("desk_select", index)) return false;
    redraw();
    const t = tile(index);
    if (t) t.focus({ preventScroll: true });
    return true;
  }

  function el(tag, attrs, ...children) {
    const node = document.createElement(tag);
    Object.entries(attrs || {}).forEach(([key, value]) => {
      if (key === "text") node.textContent = value;
      else node.setAttribute(key, value);
    });
    node.append(...children);
    return node;
  }

  window.CanopyDesk = {
    grid, tile, indexOf, cols, call, json, redraw, typing, modalOpen, goTo, el,
    setup(fn) { if (ready) fn(); else setups.push(fn); },
    onRender(fn) { renderers.push(fn); if (ready) fn(); },
  };

  const safely = (fn) => { try { fn(); } catch (err) { console.error(err); } };

  function start() {
    ready = true;
    setups.splice(0).forEach(safely);
    let queued = false;
    new MutationObserver(() => {
      if (queued) return;
      queued = true;
      setTimeout(() => { queued = false; renderers.forEach(safely); }, 0);
    }).observe(grid(), { childList: true });
    renderers.forEach(safely);
  }

  const poll = setInterval(() => {
    if (!window.pyodide || !document.querySelector("#pc-stage #plot-grid > .plot-tile")) return;
    if (!window.pyodide.globals.get("desk_select")) return;
    clearInterval(poll);
    start();
  }, 200);
})();
