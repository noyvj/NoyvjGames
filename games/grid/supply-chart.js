// R4-GRPC-4: the live supply-against-demand chart. Solid lines are the rounds played, dashed lines are the forecast for
// the round about to be played and the one after it (today's plants, demand growing as the game says it will).
(function () {
  "use strict";
  const View = window.GridView;
  const body = document.getElementById("supplychart-body");
  if (!View || !body) return;
  const NS = "http://www.w3.org/2000/svg";

  const graphic = View.el("div", "supplychart-graphic");
  graphic.id = "supplychart-graphic";
  const caption = View.el("p", "comparison-message supplychart-caption");
  caption.id = "supplychart-caption";
  const legend = View.el("p", "supplychart-legend");
  legend.innerHTML = '<span class="sc-key sc-key--demand">● Demand</span> <span class="sc-key sc-key--supply">■ Supply (your plants)</span> <span class="sc-key">┄ Forecast</span>';
  // R4-GRPC-9: the what-if slider. It only changes this drawing: how far renewable output might swing next round.
  const whatIf = View.el("div", "supplychart-whatif");
  const slider = View.el("input");
  Object.assign(slider, { type: "range", id: "supplychart-variance", min: "0", max: "50", step: "5", value: "0" });
  const label = View.el("label", null, "What if renewable output swings by");
  label.htmlFor = slider.id;
  const readout = View.el("output");
  readout.htmlFor = slider.id;
  const verdict = View.el("p", "comparison-message");
  verdict.id = "supplychart-whatif-verdict";
  whatIf.append(label, slider, readout);
  body.append(legend, graphic, caption);
  if (View.isPc) body.append(whatIf, verdict); // the what-if tool belongs to the Desktop page

  // R4-GRPC-10: the last finished run's plant mix as a dashed ghost outline around today's mix.
  const strip = View.el("div", "supplychart-lastrun");
  strip.id = "supplychart-lastrun";
  if (View.isPc) body.append(strip);

  function drawLastRun(data) {
    const last = data.last_run_mix;
    const title = View.el("p", "supplychart-lastrun-title",
      !last ? "Compare to last run: finish a run and its plant mix appears here as a dashed outline."
        : `Solid: your mix now. Dashed: ${last.built_only ? "what you built in" : "where you ended"} your last run (${last.rounds} rounds).`);
    const columns = View.el("div", "lastrun-columns");
    if (last) {
      let cleanNow = 0;
      let cleanThen = 0;
      for (const plant of data.plants.filter((item) => !item.storage)) {
        const then = last.shares[plant.type] || 0;
        if (plant.type !== "coal" && plant.type !== "gas") {
          cleanNow += plant.share;
          cleanThen += then;
        }
        const column = View.el("div", "lastrun-column");
        const track = View.el("div", "lastrun-track");
        const now = View.el("div", "lastrun-now");
        now.style.height = `${Math.round(plant.share * 100)}%`;
        const ghost = View.el("div", "lastrun-ghost");
        ghost.style.height = `${Math.round(then * 100)}%`;
        track.append(now, ghost);
        column.append(track, View.el("span", null, plant.label), View.el("span", "lastrun-pct", `${Math.round(plant.share * 100)}% / ${Math.round(then * 100)}%`));
        column.title = `${plant.label}: ${Math.round(plant.share * 100)}% now, ${Math.round(then * 100)}% last run`;
        columns.append(column);
      }
      if (data.capacity > 0) {
        const points = Math.round((cleanNow - cleanThen) * 100);
        title.textContent += points > 0 ? ` You are ${points} points cleaner now.`
          : points < 0 ? ` You are ${-points} points less clean now.` : " You are exactly as clean.";
      }
    }
    strip.replaceChildren(title, columns);
  }

  let points = [];

  // The lowest and highest supply if every renewable plant ran that far below or above nameplate (batteries cover
  // part of a shortfall, as they do in a real round).
  function swingRange(data) {
    const swing = data.renewable_capacity * Number(slider.value) / 100;
    const battery = data.plants.find((plant) => plant.type === "battery");
    const buffer = battery.count * battery.output;
    return { low: Math.max(0, data.capacity - Math.max(0, swing - buffer)), high: data.capacity + swing };
  }

  // Every round on the chart: the played ones, then two forecast points.
  function series(data) {
    const played = data.rounds.map((row) => ({ round: row.round, demand: row.demand, supply: row.supply, forecast: false }));
    return played.concat([
      { round: data.round, demand: data.demand, supply: data.capacity, forecast: true },
      { round: data.round + 1, demand: data.demand + data.growth, supply: data.capacity, forecast: true },
    ]);
  }

  function node(parent, tag, attributes, text) {
    const item = document.createElementNS(NS, tag);
    for (const [name, value] of Object.entries(attributes)) item.setAttribute(name, value);
    if (text !== undefined) item.textContent = text;
    parent.appendChild(item);
    return item;
  }

  const geometry = { left: 40, right: 10, top: 8, bottom: 20 };

  function draw(data) {
    points = series(data);
    const width = Math.max(240, Math.round(graphic.clientWidth || 320));
    const height = Math.max(150, Math.round(graphic.clientHeight || 160));
    const range = swingRange(data);
    const top = Math.max(...points.map((p) => Math.max(p.demand, p.supply)), range.high, 1) * 1.1;
    const x = (index) => geometry.left + (points.length === 1 ? 0 : index * (width - geometry.left - geometry.right) / (points.length - 1));
    const y = (value) => height - geometry.bottom - (value / top) * (height - geometry.top - geometry.bottom);
    geometry.x = x;
    geometry.y = y;
    geometry.width = width;
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
    svg.setAttribute("width", width);
    svg.setAttribute("height", height);
    svg.setAttribute("aria-hidden", "true");

    for (const share of [0, 0.5, 1]) {
      const value = top * share;
      node(svg, "line", { class: "sc-grid", x1: geometry.left, x2: width - geometry.right, y1: y(value), y2: y(value) });
      node(svg, "text", { class: "sc-label", x: geometry.left - 4, y: y(value) + 3, "text-anchor": "end" }, View.number(value));
    }
    const step = Math.max(1, Math.ceil(points.length / Math.max(2, Math.floor(width / 48))));
    points.forEach((p, index) => {
      if ((points.length - 1 - index) % step !== 0) return;
      node(svg, "text", { class: "sc-label", x: x(index), y: height - 6, "text-anchor": index === points.length - 1 ? "end" : "middle" }, `R${p.round}`);
    });

    const firstForecast = points.findIndex((p) => p.forecast);
    const path = (key, from, to) => points.slice(from, to).map((p, i) => `${x(from + i).toFixed(1)},${y(p[key]).toFixed(1)}`).join(" ");
    if (range.high > range.low) {
      const start = Math.max(0, firstForecast - 1);
      const from = `${x(start).toFixed(1)},${y(points[start].supply).toFixed(1)}`;
      const xs = points.map((p, i) => i).filter((i) => i >= firstForecast);
      const upper = xs.map((i) => `${x(i).toFixed(1)},${y(range.high).toFixed(1)}`);
      const lower = xs.map((i) => `${x(i).toFixed(1)},${y(range.low).toFixed(1)}`).reverse();
      node(svg, "polygon", { class: "sc-band", points: [from, ...upper, ...lower].join(" ") });
    }
    for (const key of ["demand", "supply"]) {
      if (firstForecast > 1) node(svg, "polyline", { class: `sc-line sc-${key}`, points: path(key, 0, firstForecast) });
      node(svg, "polyline", { class: `sc-line sc-line--forecast sc-${key}`, points: path(key, Math.max(0, firstForecast - 1), points.length) });
      points.forEach((p, index) => {
        const fill = `sc-dot sc-${key}${p.forecast ? " sc-dot--forecast" : ""}`;
        if (key === "demand") node(svg, "circle", { class: fill, cx: x(index), cy: y(p[key]), r: 3 });
        else node(svg, "rect", { class: fill, x: x(index) - 3, y: y(p[key]) - 3, width: 6, height: 6 });
      });
    }
    graphic.replaceChildren(svg);
    graphic.dispatchEvent(new CustomEvent("supplychart:drawn"));
  }

  function describe(data) {
    const gap = data.capacity - data.demand;
    const after = data.capacity - data.demand - data.growth;
    const now = gap >= 0 ? `covers it with ${View.number(gap)} to spare` : `is ${View.number(-gap)} short`;
    const later = after >= 0 ? `still covered (${View.number(after)} spare)` : `${View.number(-after)} short`;
    return `Round ${data.round}: demand ${View.number(data.demand)}, your supply ${now}. Round ${data.round + 1}: ${later} if you build nothing.`;
  }

  function judge(data) {
    const percent = Number(slider.value);
    readout.textContent = `${percent}%`;
    slider.setAttribute("aria-valuetext", `${percent} percent`);
    if (!percent) return data.weather_on ? "Weather variability is on: drag the slider to see how risky this mix is." : "Drag the slider to test how risky this mix would be if the weather varied.";
    if (!data.renewable_capacity) return "You have no solar, wind or hydro yet, so the weather cannot move your supply.";
    const range = swingRange(data);
    const gap = data.demand - range.low;
    const tail = gap > 0 ? `a bad round would leave you ${View.number(gap)} short` : "even a bad round still covers demand";
    const off = data.weather_on ? "" : " (Weather variability is off, so this cannot happen in this run.)";
    return `Round ${data.round} supply between ${View.number(range.low)} and ${View.number(range.high)}: ${tail}.${off}`;
  }

  slider.addEventListener("input", redraw);

  function redraw() {
    const data = View.data;
    if (!data) return;
    draw(data);
    verdict.textContent = judge(data);
    drawLastRun(data);
    caption.textContent = describe(data);
    graphic.setAttribute("aria-label", caption.textContent);
  }

  graphic.setAttribute("role", "img");
  View.on(redraw);
  let lastSize = "";
  if (window.ResizeObserver) {
    new ResizeObserver(() => {
      const size = `${graphic.clientWidth}x${graphic.clientHeight}`;
      if (size === lastSize) return;
      lastSize = size;
      requestAnimationFrame(redraw);
    }).observe(graphic);
  }

  window.GridChart = { graphic, geometry, redraw, get points() { return points; }, node };
})();
