// Phone layout only: swipe across the ring (either way) to see last cycle's ring beside this one, and swipe again to go
// back. The button under the ring does the same. A swipe here only changes the view; it never buys or relabels.
(function () {
  "use strict";
  const bus = window.LoopBus;
  const tools = window.LoopPhone;
  if (!bus || !tools) return;
  const el = bus.el;
  const NS = "http://www.w3.org/2000/svg";
  const SPOTS = { repair: [50, 17], reuse: [81, 72], recycle: [19, 72] };
  const ICONS = { repair: "🔧", reuse: "🔄", recycle: "♻️" };
  let pair = null;
  let toggle = null;
  let comparing = false;

  const fmt = (n) => (Math.abs(n - Math.round(n)) < 0.05 ? String(Math.round(n)) : n.toFixed(1));

  function shape(tag, attrs, text) {
    const node = document.createElementNS(NS, tag);
    Object.entries(attrs).forEach(([k, v]) => node.setAttribute(k, v));
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function miniRing(title, units, need, fraction) {
    const percent = Math.floor((fraction || 0) * 100 + 1e-6);
    const said = title + ": " + percent + "% circular; " +
      Object.keys(SPOTS).map((m) => m + " " + fmt(units[m]) + " units").join(", ");
    const svg = shape("svg", { viewBox: "0 0 100 100", role: "img", "aria-label": said });
    svg.append(shape("circle", { class: "loop-mini-track", cx: 50, cy: 54, r: 36 }));
    Object.entries(SPOTS).forEach(([m, [x, y]]) => {
      const wide = units[m] > 0 ? Math.min(9, 1 + (8 * units[m]) / Math.max(1, need)) : 0;
      svg.append(shape("line", { class: "loop-flow loop-flow--" + m, x1: x, y1: y, x2: 50, y2: 54, "stroke-width": wide }));
    });
    Object.entries(SPOTS).forEach(([m, [x, y]]) => {
      svg.append(shape("circle", { class: "loop-mini-node", cx: x, cy: y, r: 13 }),
        shape("text", { class: "loop-mini-icon", x, y: y - 1 }, ICONS[m]),
        shape("text", { class: "loop-mini-units", x, y: y + 9 }, fmt(units[m])));
    });
    svg.append(shape("text", { class: "loop-mini-percent", x: 50, y: 58 }, percent + "%"));
    return el("figure", null, svg, el("figcaption", { text: title }));
  }

  function draw(state) {
    if (!pair) return;
    tools.view.classList.toggle("loop-ring-view--compare", comparing);
    pair.hidden = !comparing;
    toggle.setAttribute("aria-pressed", String(comparing));
    toggle.textContent = comparing ? "Back to the ring" : "Compare with last cycle";
    if (!comparing || !state) return;
    pair.textContent = "";
    const now = Object.fromEntries(Object.keys(SPOTS).map((m) => [m, state.measures[m].supply]));
    pair.append(
      state.last
        ? miniRing("Last cycle (" + state.last.cycle + ")", state.last, state.need, state.last_fraction)
        : el("p", { class: "loop-mini-empty", text: "No last cycle yet: press Advance Cycle first." }),
      miniRing("Now (" + state.cycle + ")", now, state.need, state.fraction));
  }

  function set(on) {
    comparing = on;
    draw(tools.state());
  }

  tools.ready.push((view) => {
    pair = el("div", { class: "loop-compare" });
    pair.hidden = true;
    toggle = el("button", { type: "button", id: "loop-compare-button", class: "secondary", onclick: () => set(!comparing) });
    view.append(pair, toggle);
    bus.swipe(view, () => {
      if (tools.zoomed && tools.zoomed()) return; // a zoomed ring is panned instead
      tools.taps.swallow = true;
      setTimeout(() => { tools.taps.swallow = false; }, 60);
      set(!comparing);
    });
  });
  tools.drawn.push(draw);
})();
