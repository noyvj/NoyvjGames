// R4-THPC, Desktop only: one temperature chart of every region (THPC-2): each line has its own dash pattern and
// marker shape, and the legend hides or shows a line. Reads desk_data(); changes nothing in the run.
(function () {
  "use strict";
  const desk = window.ThawDesk;
  if (!desk) return;
  const { el, svg, KEYS, NAMES } = desk;

  const W = 760, H = 320, LEFT = 52, RIGHT = 14, TOP = 14, BOTTOM = 26;
  const HIDDEN_KEY = "thaw-desk-hidden-lines";
  const hidden = new Set(desk.load(HIDDEN_KEY, []));
  let view = null; // what was last drawn: { d, first, last, x, y }
  let cursor = null;

  // The marker that goes with each region, so lines can be told apart without colour.
  function marker(key, x, y, r) {
    if (key === "a") return svg("circle", { class: "desk-mark desk-mark--a", cx: x, cy: y, r });
    if (key === "b") return svg("rect", { class: "desk-mark desk-mark--b", x: x - r, y: y - r, width: 2 * r, height: 2 * r });
    const points = key === "c" ? [[x, y - r], [x + r, y + r], [x - r, y + r]]
      : [[x, y - r * 1.3], [x + r * 1.3, y], [x, y + r * 1.3], [x - r * 1.3, y]];
    return svg("polygon", { class: "desk-mark desk-mark--" + key, points: points.map((p) => p.join(",")).join(" ") });
  }

  const legend = el("div", { class: "desk-legend", role: "group", "aria-label": "Show or hide a region's line" });
  const tools = el("div", { class: "desk-tools" });
  const chart = svg("svg", { class: "desk-chart-svg", viewBox: `0 0 ${W} ${H}`, tabindex: "0", role: "img" });
  const readout = el("p", { class: "desk-pane-readout", role: "status" });
  const panel = desk.windowPanel("desk-chart-panel", "Temperature chart", "\u{1F4C8} Temperature chart", "Details", () => { cursor = null; draw(); });
  panel.append(tools, legend, chart, readout);

  KEYS.forEach((key) => {
    const icon = svg("svg", { class: "desk-legend-icon", viewBox: "0 0 30 12", "aria-hidden": "true" },
      svg("line", { class: "desk-line desk-line--" + key, x1: 0, x2: 30, y1: 6, y2: 6 }), marker(key, 15, 6, 3.5));
    const button = el("button", { type: "button", class: "secondary desk-legend-button", "data-line": key }, icon, NAMES[key]);
    button.addEventListener("click", () => {
      if (hidden.has(key)) hidden.delete(key); else hidden.add(key);
      desk.store(HIDDEN_KEY, [...hidden]);
      draw();
    });
    legend.append(button);
  });

  // THPC-6: the whole run, or the last 10 rounds. The mouse wheel over the graph (or + and -) switches.
  const RECENT = 10, ZOOM_KEY = "thaw-desk-zoom";
  let recent = desk.load(ZOOM_KEY, false) === true;
  const range = (n) => [recent ? Math.max(0, n - RECENT) : 0, Math.max(0, n - 1)];
  const whole = el("button", { type: "button", class: "secondary", text: "Whole run", onclick: () => zoom(false) });
  const last10 = el("button", { type: "button", class: "secondary", text: "Last 10 rounds", onclick: () => zoom(true) });
  tools.append(whole, last10, el("span", { class: "desk-hint", text: "Mouse wheel over the graph switches too." }));
  function zoom(near) {
    if (near !== recent) { recent = near; cursor = null; desk.store(ZOOM_KEY, recent); }
    draw();
  }
  function markZoom() {
    whole.setAttribute("aria-pressed", recent ? "false" : "true");
    last10.setAttribute("aria-pressed", recent ? "true" : "false");
  }

  function draw() {
    const d = desk.data();
    if (!d) { readout.textContent = "The game is still starting."; return; }
    legend.querySelectorAll("[data-line]").forEach((button) => {
      const key = button.getAttribute("data-line");
      button.hidden = key === "d" && !d.dShown;
      button.setAttribute("aria-pressed", hidden.has(key) ? "false" : "true");
      button.title = (hidden.has(key) ? "Show " : "Hide ") + NAMES[key];
    });
    const lines = KEYS.filter((key) => !hidden.has(key) && (key !== "d" || d.dShown));
    const n = Math.max(0, ...KEYS.map((key) => d.regions[key].temp.length));
    const [first, last] = range(n);
    markZoom();
    chart.textContent = "";
    view = null;
    if (n < 1) {
      readout.textContent = "Advance a round to draw a curve.";
      chart.setAttribute("aria-label", "Temperature chart: no rounds yet.");
      return;
    }
    const inRange = lines.flatMap((key) => d.regions[key].temp.slice(first, last + 1));
    const lo = Math.min(...inRange, first === 0 ? 0 : Infinity, d.threshold);
    const hi = Math.max(...inRange, d.threshold + 1);
    const span = last - first;
    const x = (i) => LEFT + (span ? ((i - first) * (W - LEFT - RIGHT)) / span : (W - LEFT - RIGHT) / 2);
    const y = (v) => TOP + ((hi - v) / ((hi - lo) || 1)) * (H - TOP - BOTTOM);
    for (let tick = 0; tick <= 4; tick++) {
      const v = lo + ((hi - lo) * tick) / 4;
      chart.append(svg("line", { class: "desk-grid", x1: LEFT, x2: W - RIGHT, y1: y(v), y2: y(v) }),
        svg("text", { class: "desk-text", x: LEFT - 6, y: y(v) + 3, "text-anchor": "end", text: desk.deg(d, v, true) }));
    }
    chart.append(svg("line", { class: "desk-threshold", x1: LEFT, x2: W - RIGHT, y1: y(d.threshold), y2: y(d.threshold) }),
      svg("text", { class: "desk-text", x: W - RIGHT, y: y(d.threshold) - 4, "text-anchor": "end", text: "melt threshold" }),
      svg("text", { class: "desk-text", x: LEFT, y: H - 8, text: "round " + (first + 1) }),
      svg("text", { class: "desk-text", x: W - RIGHT, y: H - 8, "text-anchor": "end", text: "round " + (last + 1) }));
    const every = Math.max(1, Math.ceil((span + 1) / 12));
    lines.forEach((key, order) => {
      const temps = d.regions[key].temp;
      const shownIndexes = [];
      for (let i = first; i <= Math.min(last, temps.length - 1); i++) shownIndexes.push(i);
      chart.append(svg("polyline", { class: "desk-line desk-line--" + key, "data-line": key, points: shownIndexes.map((i) => `${x(i)},${y(temps[i])}`).join(" ") }));
      // Markers are staggered so lines that run on top of each other still show every shape.
      shownIndexes.filter((i) => (i - first) % every === Math.floor((order * every) / lines.length) || (i === last && order === 0))
        .forEach((i) => chart.append(marker(key, x(i), y(temps[i]), 4)));
    });
    chart.append(svg("line", { class: "desk-cursor", x1: 0, x2: 0, y1: TOP, y2: H - BOTTOM }));
    view = { d, first, last, x, y, lines };
    chart.setAttribute("aria-label", `Temperature chart, rounds ${first + 1} to ${last + 1}, ${lines.length} of the regions shown. Arrow keys read each round.`);
    point();
  }

  function at() { return view ? Math.max(view.first, Math.min(view.last, cursor === null ? view.last : cursor)) : -1; }

  function point() {
    if (!view) return;
    const i = at();
    const line = chart.querySelector(".desk-cursor");
    line.setAttribute("x1", view.x(i));
    line.setAttribute("x2", view.x(i));
    const parts = view.lines.filter((key) => i < view.d.regions[key].temp.length)
      .map((key) => `${NAMES[key]} ${desk.deg(view.d, view.d.regions[key].temp[i], true)}`);
    readout.textContent = `Round ${i + 1}: ${parts.join(", ") || "every line is hidden"}`;
  }

  function indexAt(e) {
    const rect = chart.getBoundingClientRect();
    const px = ((e.clientX - rect.left) / rect.width) * W;
    const span = view.last - view.first;
    return view.first + Math.max(0, Math.min(span, Math.round(((px - LEFT) / (W - LEFT - RIGHT)) * span)));
  }

  chart.addEventListener("pointermove", (e) => { if (view) { cursor = indexAt(e); point(); } });
  chart.addEventListener("wheel", (e) => {
    if (!e.deltaY) return;
    e.preventDefault();
    zoom(e.deltaY < 0);
  }, { passive: false });
  chart.addEventListener("keydown", (e) => {
    if (!view) return;
    if (e.key === "+" || e.key === "=" || e.key === "-") { e.preventDefault(); zoom(e.key !== "-"); return; }
    const next = { ArrowLeft: at() - 1, ArrowRight: at() + 1, Home: view.first, End: view.last }[e.key];
    if (e.key === "Enter") { e.preventDefault(); if (desk.openRound) desk.openRound(at() + 1); return; }
    if (next === undefined) return;
    e.preventDefault();
    cursor = Math.max(view.first, Math.min(view.last, next));
    point();
  });

  desk.chart = { panel, chart, tools, draw, indexAt: (e) => (view ? indexAt(e) : null), view: () => view };
  desk.onRender(() => { if (!panel.hidden) draw(); });
})();
