// Phone layout only. R4-GRMO-3: drag a finger along the supply chart to read each round in a floating bubble. Dragging
// sideways reads the chart, dragging up or down still scrolls the page; the arrow keys step through the rounds too.
(function () {
  "use strict";
  const View = window.GridView;
  const Chart = window.GridChart;
  if (!View || View.isPc || !Chart) return;
  const phone = window.matchMedia("(max-width: 640px)");
  const graphic = Chart.graphic;

  const holder = View.el("div", "m-chart-holder");
  const bubble = View.el("div", "m-bubble m-only");
  bubble.id = "m-chart-bubble";
  bubble.setAttribute("role", "status");
  bubble.hidden = true;
  graphic.before(holder);
  holder.append(graphic, bubble);
  graphic.tabIndex = 0;

  let index = null;

  function show(at) {
    const points = Chart.points;
    const svg = graphic.querySelector("svg");
    if (!points.length || !svg) return;
    index = Math.max(0, Math.min(points.length - 1, at));
    const point = points[index];
    const x = Chart.geometry.x(index);
    let cursor = svg.querySelector(".sc-cursor");
    if (!cursor) cursor = Chart.node(svg, "line", { class: "sc-cursor", y1: 0 });
    cursor.setAttribute("x1", x);
    cursor.setAttribute("x2", x);
    cursor.setAttribute("y2", svg.getAttribute("height"));
    const gap = point.supply - point.demand;
    bubble.textContent = `Round ${point.round}${point.forecast ? " (forecast)" : ""}: supply ${View.number(point.supply)}, demand ${View.number(point.demand)}, ${gap < 0 ? `${View.number(-gap)} short` : `${View.number(gap)} spare`}`;
    bubble.hidden = false;
    const width = bubble.offsetWidth;
    bubble.style.left = `${Math.max(0, Math.min(x - width / 2, holder.clientWidth - width))}px`;
  }

  function hide() {
    bubble.hidden = true;
    index = null;
    const cursor = graphic.querySelector(".sc-cursor");
    if (cursor) cursor.remove();
  }

  function nearest(clientX) {
    const count = Chart.points.length;
    const x = clientX - graphic.getBoundingClientRect().left;
    const first = Chart.geometry.x(0);
    const step = count > 1 ? Chart.geometry.x(1) - first : 1;
    return Math.round((x - first) / step);
  }

  let reading = null;
  graphic.addEventListener("pointerdown", (event) => {
    if (!phone.matches || !event.isPrimary) return;
    reading = event.pointerId;
    try { graphic.setPointerCapture(event.pointerId); } catch (error) { /* synthetic events have no active pointer */ }
    show(nearest(event.clientX));
  });
  graphic.addEventListener("pointermove", (event) => {
    if (reading === event.pointerId) show(nearest(event.clientX));
  });
  const release = () => { reading = null; }; // the bubble stays so it can be read after the finger lifts
  graphic.addEventListener("pointerup", release);
  graphic.addEventListener("pointercancel", release);
  document.addEventListener("pointerdown", (event) => { if (!holder.contains(event.target)) hide(); });
  graphic.addEventListener("keydown", (event) => {
    if (!phone.matches) return;
    if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
      event.preventDefault();
      const last = Chart.points.length - 1;
      show(index === null ? last : index + (event.key === "ArrowLeft" ? -1 : 1));
    } else if (event.key === "Escape") {
      hide();
    }
  });
  graphic.addEventListener("supplychart:drawn", () => { if (!bubble.hidden) show(index); });
  View.on(() => {
    // The chart takes keys and a finger here, so it is described rather than treated as a plain picture.
    graphic.setAttribute("role", "application");
    graphic.setAttribute("aria-roledescription", "chart: left and right arrows read each round");
  });
})();
