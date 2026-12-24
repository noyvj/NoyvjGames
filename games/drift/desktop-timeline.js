/* R4-DRPC 6 and 8: the Town view's own readouts. A bar that stays at the top of the window with the wellbeing
   band, strain and a small trend line, and a strip along the bottom where scrolling (or the arrow keys)
   steps back through the rounds and shows the town as it was. Reads only. */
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
    // Outside the map's own box, so the map stays the one picture inside it.
    body.parentNode.insertBefore(sticky, body);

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

    // ---- R4-DRPC-8: the timeline strip -----------------------------------------------------
    const range = desk.el("input", { type: "range", id: "desk-time-range", min: "0", step: "1", "aria-label": "Show the town after an earlier round" });
    const back = desk.el("button", { type: "button", class: "secondary", "aria-label": "One round earlier", text: "◀" });
    const fwd = desk.el("button", { type: "button", class: "secondary", "aria-label": "One round later", text: "▶" });
    const now = desk.el("button", { type: "button", class: "secondary", text: "Now" });
    const label = desk.el("span", { class: "desk-time-label", role: "status" });
    const strip = desk.el("div", { id: "desk-timeline" }, desk.el("span", { text: "Timeline" }), back, range, fwd, now, label);
    (api.stage.closest(".desk-stagewrap") || api.stage).after(strip);
    let frames = [], at = 0; // at === frames.length means the present

    function show(i) {
      at = Math.max(0, Math.min(frames.length, i));
      range.value = String(at);
      const r = frames[at];
      back.disabled = at === 0;
      fwd.disabled = now.disabled = !r;
      label.textContent = r ? `After round ${r.round}: ${Math.round(r.capacity)} capacity, ${Math.round(r.arrivals)} arrived that round, strain ${r.level}.`
        : frames.length ? "Showing now. Scroll here to look back." : "Play a round to start the timeline.";
      range.setAttribute("aria-valuetext", r ? "After round " + r.round : "Now");
      api.showPast(r ? {
        round: r.round, housing: r.cap_housing, services: r.cap_services, infrastructure: r.cap_infrastructure, community: r.community,
        total_arrivals: r.total_arrivals, covered: r.covered, last_arrivals: r.arrivals, strain: r.level,
      } : null);
    }
    function refresh() {
      const data = desk.data();
      if (!data) return;
      const next = data.rows.filter((r) => r.capacity !== null);
      const same = JSON.stringify(next) === JSON.stringify(frames);
      if (same && range.max === String(next.length)) return;
      frames = next;
      range.max = String(frames.length);
      range.disabled = !frames.length;
      show(frames.length);
    }
    range.addEventListener("input", () => show(Number(range.value)));
    back.addEventListener("click", () => show(at - 1));
    fwd.addEventListener("click", () => show(at + 1));
    now.addEventListener("click", () => show(frames.length));
    strip.addEventListener("wheel", (e) => {
      e.preventDefault();
      const delta = Math.abs(e.deltaY) >= Math.abs(e.deltaX) ? e.deltaY : e.deltaX;
      if (delta) show(at + (delta < 0 ? -1 : 1));
    }, { passive: false });
    desk.onRedraw(refresh);
    new MutationObserver(() => { if (api.ui.panel.hidden && api.isPast()) show(frames.length); })
      .observe(api.ui.panel, { attributes: true, attributeFilter: ["hidden"] });
  }

  if (window.DriftTownView && window.DriftTownView.api) start();
  else document.addEventListener("townview-ready", start, { once: true });
})();
