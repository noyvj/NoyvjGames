/* R4-DRPC 6 and 8: the Town view's own readouts. A bar that stays at the top of the window with the wellbeing
   band, strain and a small trend line. Reads only. */
(function () {
  "use strict";
  const desk = window.DriftDesk;
  if (!desk) return;
  const NS = "http://www.w3.org/2000/svg";

  function start() {
    const api = window.DriftTownView && window.DriftTownView.api;
    if (!api) return;
    const body = api.bar.parentNode;

    // ---- R4-DRPC-6: the sticky bar ---------------------------------------------------------
    const band = desk.el("strong", {}), strain = desk.el("span", {});
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", "0 0 120 28");
    svg.setAttribute("preserveAspectRatio", "none");
    svg.setAttribute("role", "img");
    const lines = ["desk-trend-wellbeing", "desk-trend-strain"].map((name) => {
      const line = document.createElementNS(NS, "polyline");
      line.setAttribute("class", name);
      svg.appendChild(line);
      return line;
    });
    const sticky = desk.el("div", { id: "desk-sticky", "aria-label": "Key numbers" }, band, strain, svg,
      desk.el("span", { class: "desk-sticky-key", text: "solid wellbeing, dashed strain" }));
    body.insertBefore(sticky, api.bar);

    function renderBar() {
      const data = desk.data();
      if (!data) return;
      const now = data.now;
      band.textContent = `${now.band} (wellbeing ${Math.round(now.wellbeing)})`;
      strain.textContent = `Strain ${Math.round(now.strain * 100)}% ${now.level}`;
      const recent = data.rows.slice(-20);
      [recent.map((r) => r.wellbeing), recent.map((r) => r.strain * 100)].forEach((series, k) => {
        const values = series.length === 1 ? series.concat(series) : series;
        const step = 120 / Math.max(1, values.length - 1);
        lines[k].setAttribute("points", values.map((v, i) => `${(i * step).toFixed(1)},${(26 - (Math.min(100, v) / 100) * 24).toFixed(1)}`).join(" "));
      });
      svg.setAttribute("aria-label", recent.length
        ? `Trend over the last ${desk.plural(recent.length, "round")}: wellbeing from ${Math.round(recent[0].wellbeing)} to ${Math.round(now.wellbeing)}, strain now ${Math.round(now.strain * 100)} percent.`
        : "No rounds yet, so no trend.");
    }
    desk.onRedraw(renderBar);
  }

  if (window.DriftTownView && window.DriftTownView.api) start();
  else document.addEventListener("townview-ready", start, { once: true });
})();
