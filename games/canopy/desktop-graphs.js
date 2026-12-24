/* R4-CAPC-9: on a window wider than 1700px, income, biodiversity and relations run as three live graphs in the
   side column. */
(function () {
  "use strict";
  const desk = window.CanopyDesk;
  if (!desk) return;
  const WIDE = "(min-width: 1701px)";
  const GRAPHS = [["income", "💰 Income", null], ["biodiversity", "🦋 Biodiversity", null], ["relations", "🏘️ Relations", 100]];
  const NS = "http://www.w3.org/2000/svg";

  desk.setup(function () {
    const box = desk.el("section", { id: "desk-graphs", class: "desk-tray section", "aria-label": "Trends" });
    const side = document.getElementById("pc-side");
    side.insertBefore(box, document.getElementById("desk-seeds"));
    const parts = GRAPHS.map(([key, title, fixedTop]) => {
      const value = desk.el("strong", {});
      const svg = document.createElementNS(NS, "svg");
      svg.setAttribute("viewBox", "0 0 200 48");
      svg.setAttribute("preserveAspectRatio", "none");
      svg.setAttribute("role", "img");
      const line = document.createElementNS(NS, "polyline");
      svg.appendChild(line);
      box.append(desk.el("p", { class: "desk-graph-title" }, desk.el("span", { text: title }), value), svg);
      return { key, title, fixedTop, value, svg, line };
    });
    box.appendChild(desk.el("p", { class: "desk-graph-note", text: "The last two minutes, one point per tick." }));

    const media = window.matchMedia(WIDE);
    function render() {
      if (!media.matches) return;
      const data = desk.json("desk_series_json");
      if (!data) return;
      parts.forEach((part) => {
        const series = data[part.key];
        const low = part.fixedTop ? 0 : Math.min(...series, 0);
        const top = part.fixedTop || Math.max(...series, 1);
        const step = 200 / Math.max(1, series.length - 1);
        part.line.setAttribute("points", series.map((v, i) => (i * step).toFixed(1) + "," + (46 - (v - low) / (top - low || 1) * 44).toFixed(1)).join(" "));
        const latest = series.length ? series[series.length - 1] : 0;
        part.value.textContent = String(latest);
        part.svg.setAttribute("aria-label", part.title.replace(/^\S+ /, "") + " graph: started at " + (series[0] || 0) + ", now " + latest);
      });
    }
    media.addEventListener("change", render);
    desk.onRender(render);
  });
})();
