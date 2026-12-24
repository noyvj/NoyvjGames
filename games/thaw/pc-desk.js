// R4-THPC, Desktop only: the shared helpers for the pc-*.js files and the four-pane comparison (THPC-1).
// Everything here reads the game through desk_data() (thaw_desk.py); nothing changes the run.
(function () {
  "use strict";
  const game = document.getElementById("game");
  if (window.NOYVJ_LAYOUT !== "pc" || !game || !window.NOYVJ_PC_WINDOWS) return;

  const SVGNS = "http://www.w3.org/2000/svg";
  function fill(node, attrs, kids) {
    Object.entries(attrs || {}).forEach(([name, value]) => {
      if (name === "text") node.textContent = value;
      else if (name.startsWith("on")) node.addEventListener(name.slice(2), value);
      else if (value !== null && value !== undefined) node.setAttribute(name, value);
    });
    kids.forEach((kid) => { if (kid !== null && kid !== undefined) node.append(kid); });
    return node;
  }
  const el = (tag, attrs, ...kids) => fill(document.createElement(tag), attrs, kids);
  const svg = (tag, attrs, ...kids) => fill(document.createElementNS(SVGNS, tag), attrs, kids);

  function load(key, fallback) {
    try { const v = JSON.parse(localStorage.getItem(key)); return v === null ? fallback : v; } catch (e) { return fallback; }
  }
  function store(key, value) {
    try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) { /* not kept this session */ }
  }

  // Calls a Python function by name; null until the engine is ready.
  function py(name, ...args) {
    if (!window.pyodide) return null;
    const fn = window.pyodide.globals.get(name);
    if (!fn) return null;
    try { return fn(...args); } finally { if (fn.destroy) fn.destroy(); }
  }
  function data() {
    const text = py("desk_data");
    return text ? JSON.parse(text) : null;
  }

  function deg(d, value, plus) {
    if (value === null || value === undefined) return "not recorded";
    const sign = plus && value >= 0 ? "+" : "";
    if (d.unit === "f") return sign + (value * 1.8).toFixed(1) + "\u00b0F";
    if (d.unit === "k") return sign + value.toFixed(1) + " K";
    return sign + value.toFixed(1) + "\u00b0";
  }
  const pct = (v) => (v === null || v === undefined ? "not recorded" : Math.round(v * 100) + "%");

  const KEYS = ["a", "b", "c", "d"];
  const NAMES = { a: "Region A", b: "Region B", c: "Region C", d: "Region D (worst case)" };

  // A hidden panel plus its opener in a Menu group; the shell turns it into a window. onShow runs on every open.
  function windowPanel(id, title, label, group, onShow) {
    const panel = el("div", { id, class: "section desk-panel" });
    panel.hidden = true;
    const button = el("button", {
      type: "button", id: id + "-button", class: "secondary", text: label,
      onclick: () => { panel.hidden = !panel.hidden; },
    });
    game.append(button, panel);
    window.NOYVJ_PC_WINDOWS.push({ panel: id, toggle: button.id, title });
    const menu = ((window.NOYVJ_PC_TOOLBAR || {}).menu || []).find((g) => g.heading === group);
    if (menu) menu.ids.push(button.id);
    if (onShow) new MutationObserver(() => { if (!panel.hidden) onShow(); }).observe(panel, { attributes: true, attributeFilter: ["hidden"] });
    return panel;
  }

  // Run fn after the game redraws (the round, funds, log or bank text is rewritten by render()).
  const listeners = [];
  let queued = false;
  function onRender(fn) { listeners.push(fn); }
  const watcher = new MutationObserver(() => {
    if (queued) return;
    queued = true;
    setTimeout(() => { queued = false; listeners.forEach((fn) => fn()); }, 0);
  });
  ["round-display", "funds-display", "science-log-list", "carbon-bank-display", "temperature-display", "output-count",
    "preserve-count", "monitor-count"].forEach((id) => {
    const node = document.getElementById(id);
    if (node) watcher.observe(node, { childList: true, characterData: true, subtree: true });
  });

  // Is a dialog, the opening screen or a tutorial card in the way, or is the player typing?
  function blocked(event) {
    if (event && /^(INPUT|TEXTAREA|SELECT)$/.test((event.target && event.target.tagName) || "")) return true;
    const shown = document.querySelectorAll("#opening-screen, #tutorial-card, #confirm-dialog-overlay:not([hidden]), #kb-shortcuts-panel:not([hidden])");
    return [...shown].some((n) => n.getBoundingClientRect().width > 0);
  }

  window.ThawDesk = { el, svg, load, store, py, data, deg, pct, KEYS, NAMES, windowPanel, onRender, blocked };

  // --- THPC-1: four panes, one time cursor --------------------------------------------------------------------------
  const W = 360, H = 130, PAD = 8;
  let cursor = null;        // index of the round under the shared cursor; null follows the newest
  let shown = null;         // the data last drawn
  const grid = el("div", { class: "desk-panes" });
  const note = el("p", { class: "comparison-message", text: "Drag across any graph, or focus one and use the arrow keys, Home and End: the cursor moves in all four. Double-click or press Enter for that round's details." });
  const panel = windowPanel("desk-panes-panel", "Four regions side by side", "\u{1F5FA} Four panes", "Details", () => { cursor = null; draw(); });
  panel.append(note, grid);

  const panes = {};
  KEYS.forEach((key) => {
    const chart = svg("svg", { class: "desk-pane-svg", viewBox: `0 0 ${W} ${H}`, tabindex: "0", role: "img" });
    const readout = el("p", { class: "desk-pane-readout", role: "status" });
    const box = el("div", { class: "desk-pane", "data-region": key }, el("h3", { text: NAMES[key] }), chart, readout);
    grid.append(box);
    panes[key] = { chart, readout };
    let dragging = false;
    const move = (e) => {
      if (!shown) return;
      const rect = chart.getBoundingClientRect();
      const x = ((e.clientX - rect.left) / rect.width) * W;
      const n = shown.length;
      if (n < 1) return;
      cursor = Math.max(0, Math.min(n - 1, Math.round(((x - PAD) / (W - 2 * PAD)) * (n - 1))));
      point();
    };
    chart.addEventListener("pointerdown", (e) => {
      if (e.button !== 0) return;
      dragging = true;
      try { chart.setPointerCapture(e.pointerId); } catch (err) { /* a synthetic event has no pointer */ }
      move(e);
    });
    chart.addEventListener("pointermove", (e) => { if (dragging) move(e); });
    ["pointerup", "pointercancel"].forEach((type) => chart.addEventListener(type, () => { dragging = false; }));
    chart.addEventListener("dblclick", () => openRound());
    chart.addEventListener("keydown", (e) => {
      if (!shown || !shown.length) return;
      const at = cursor === null ? shown.length - 1 : cursor;
      const next = { ArrowLeft: at - 1, ArrowRight: at + 1, Home: 0, End: shown.length - 1 }[e.key];
      if (e.key === "Enter") { e.preventDefault(); openRound(); return; }
      if (next === undefined) return;
      e.preventDefault();
      cursor = Math.max(0, Math.min(shown.length - 1, next));
      point();
    });
  });

  function openRound() {
    if (window.ThawDesk.openRound && shown && shown.length) window.ThawDesk.openRound((cursor === null ? shown.length - 1 : cursor) + 1);
  }

  function draw() {
    const d = data();
    if (!d) { note.textContent = "The game is still starting."; return; }
    const visible = (key) => key !== "d" || d.dShown;
    const all = KEYS.filter(visible).flatMap((key) => d.regions[key].temp);
    const n = Math.max(0, ...KEYS.map((key) => d.regions[key].temp.length));
    const lo = Math.min(0, ...all), hi = Math.max(d.threshold + 1, ...all);
    const x = (i) => PAD + (n > 1 ? (i * (W - 2 * PAD)) / (n - 1) : (W - 2 * PAD) / 2);
    const y = (v) => H - PAD - ((v - lo) / ((hi - lo) || 1)) * (H - 2 * PAD);
    shown = Array.from({ length: n }, () => null);
    shown.data = d;
    shown.x = x;
    shown.y = y;
    KEYS.forEach((key) => {
      const { chart, readout } = panes[key];
      chart.textContent = "";
      const temps = d.regions[key].temp;
      if (!visible(key)) {
        readout.textContent = "Reveal Region D in the Menu to see it here.";
        chart.setAttribute("aria-label", NAMES[key] + ": not revealed yet.");
        return;
      }
      chart.setAttribute("aria-label", `${NAMES[key]} temperature over ${temps.length} rounds. Arrow keys move the shared cursor.`);
      chart.append(svg("line", { class: "desk-threshold", x1: 0, x2: W, y1: y(d.threshold), y2: y(d.threshold) }),
        svg("text", { class: "desk-text", x: W - 4, y: y(d.threshold) - 3, "text-anchor": "end", text: "melt " + deg(d, d.threshold, true) }),
        svg("polyline", { class: "desk-line desk-line--" + key, points: temps.map((v, i) => `${x(i)},${y(v)}`).join(" ") }),
        svg("line", { class: "desk-cursor", x1: 0, x2: 0, y1: 0, y2: H }), svg("circle", { class: "desk-dot", r: 3.5 }));
    });
    point();
  }

  function point() {
    if (!shown) return;
    const d = shown.data, n = shown.length;
    const at = cursor === null ? n - 1 : Math.min(cursor, n - 1);
    KEYS.forEach((key) => {
      if (key === "d" && !d.dShown) return;
      const { chart, readout } = panes[key];
      const r = d.regions[key];
      const line = chart.querySelector(".desk-cursor"), dot = chart.querySelector(".desk-dot");
      const has = at >= 0 && at < r.temp.length;
      if (line) line.style.display = dot.style.display = has ? "block" : "none";
      if (!has) { readout.textContent = n ? "No reading for this round." : "Advance a round to draw a curve."; return; }
      line.setAttribute("x1", shown.x(at));
      line.setAttribute("x2", shown.x(at));
      dot.setAttribute("cx", shown.x(at));
      dot.setAttribute("cy", shown.y(r.temp[at]));
      readout.textContent = `Round ${at + 1}: ${deg(d, r.temp[at], true)}, dampening ${pct(r.damp[at])}`;
    });
  }

  onRender(() => { if (!panel.hidden) draw(); });
})();
