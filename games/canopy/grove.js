/* The Activities panel: one place for Canopy's side activities. Each activity file calls CanopyGrove.register();
   this file draws the list and the open activity. Python holds the rules; these files only draw and ask. */
(function () {
  "use strict";
  if (window.CanopyGrove) return;
  const panel = document.getElementById("grove-panel");
  const toggle = document.getElementById("grove-toggle-button");
  if (!panel || !toggle) return;

  const specs = new Map();
  const tickers = [];
  let openId = null;

  function el(tag, attrs, ...children) {
    const svg = /^(svg|g|path|circle|rect|line|polygon|polyline|ellipse|text|title|defs|filter|feTurbulence|feDisplacementMap|radialGradient|stop)$/.test(tag);
    const node = svg ? document.createElementNS("http://www.w3.org/2000/svg", tag) : document.createElement(tag);
    Object.entries(attrs || {}).forEach(([key, value]) => {
      if (value === null || value === undefined || value === false) return;
      if (key === "text") node.textContent = value;
      else if (key === "onClick") node.addEventListener("click", value);
      else node.setAttribute(key, value === true ? "" : value);
    });
    if (tag === "button" && !(attrs || {}).type) node.setAttribute("type", "button");
    node.append(...children.filter((c) => c !== null && c !== undefined));
    return node;
  }
  const button = (text, onClick, attrs) => el("button", Object.assign({ class: "secondary grove-button", text, onClick }, attrs || {}));

  /* Calls a Python function of the game; a missing one is null. */
  function call(name, ...args) {
    const fn = window.pyodide && window.pyodide.globals.get(name);
    if (!fn) return null;
    const out = fn(...args);
    fn.destroy();
    return out;
  }
  function json(name, ...args) {
    const text = call(name, ...args);
    return text ? JSON.parse(text) : null;
  }
  const redraw = () => call("render");

  function register(spec) {
    specs.set(spec.id, spec);
    if (!panel.hidden && (!openId || openId === spec.id)) draw();
  }

  function drawList() {
    const list = el("div", { class: "grove-list" });
    [...specs.values()].sort((a, b) => a.order - b.order).forEach((spec) => {
      list.append(button(spec.icon + " " + spec.title, () => open(spec.id), { id: "grove-open-" + spec.id, class: "secondary grove-button grove-card" }));
    });
    panel.replaceChildren(el("h2", { class: "settings-panel-heading", text: "Activities" }),
      el("p", { class: "species-note", text: "Side things to do in and around your forest. Nothing here is timed." }), list);
  }

  function draw() {
    if (!openId || !specs.has(openId)) { drawList(); return; }
    const spec = specs.get(openId);
    const body = el("div", { class: "grove-activity", id: "grove-activity-" + spec.id });
    const back = button("← All activities", () => { openId = null; drawList(); });
    back.id = "grove-back";
    panel.replaceChildren(back, el("h2", { class: "settings-panel-heading", text: spec.icon + " " + spec.title }), body);
    spec.render(body);
  }

  /* Redraws the open activity, keeping the keyboard focus on the control with the same id. */
  function refresh() {
    if (panel.hidden) return;
    const active = document.activeElement;
    const focusId = active && panel.contains(active) ? active.id : null;
    draw();
    if (focusId) {
      const again = document.getElementById(focusId);
      if (again) again.focus({ preventScroll: true });
    }
  }

  function open(id) {
    openId = id;
    panel.hidden = false;
    toggle.setAttribute("aria-expanded", "true");
    call("grove_opened", id);
    draw();
    const back = document.getElementById("grove-back");
    if (back) back.focus({ preventScroll: true });
  }

  toggle.addEventListener("click", () => {
    panel.hidden = !panel.hidden;
    toggle.setAttribute("aria-expanded", String(!panel.hidden));
    if (!panel.hidden) draw();
  });

  /* A button for every plot, laid out like the forest. */
  function plotPicker(chosen, onPick, prefix) {
    const data = json("plot_views_json");
    const box = el("div", { class: "grove-plots", style: "grid-template-columns: repeat(" + data.cols + ", minmax(0, 1fr))" });
    data.plots.forEach((plot) => {
      box.append(button(plot.label, () => onPick(plot.index), { id: (prefix || "pick") + "-" + plot.index, "aria-pressed": String(plot.index === chosen) }));
    });
    return box;
  }

  window.CanopyGrove = {
    el, button, call, json, redraw, register, open, refresh, plotPicker,
    isOpen: (id) => !panel.hidden && openId === id,
    /* Once a second while the page is showing, for the few things that follow the forest. */
    everySecond(fn) { tickers.push(fn); },
  };
  setInterval(() => { if (!document.hidden) tickers.forEach((fn) => fn()); }, 1000);

  const link = document.createElement("link");
  link.rel = "stylesheet";
  link.href = "grove.css";
  document.head.appendChild(link);
})();
