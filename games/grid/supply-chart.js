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
  body.append(legend, graphic, caption);

  let points = [];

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
    const top = Math.max(...points.map((p) => Math.max(p.demand, p.supply)), 1) * 1.1;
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

  function redraw() {
    const data = View.data;
    if (!data) return;
    draw(data);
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
