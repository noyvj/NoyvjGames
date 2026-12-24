// The investment ring made interactive (Desktop and phone): a flow line from each node to the middle, as thick as the
// units it sends back each cycle, its number beside the node, and a dashed extra line for a planned or previewed
// change. The ring elements themselves are the page's own; render() still writes their classes.
(function () {
  "use strict";
  const MEASURES = ["repair", "reuse", "recycle"];
  const SPOTS = { repair: [50, 4], reuse: [88, 74], recycle: [12, 74] }; // the same places as the CSS
  const NS = "http://www.w3.org/2000/svg";
  let ring = null;
  let lines = null;
  let shown = null; // {state, preview}

  const fmt = (n) => (Math.abs(n - Math.round(n)) < 0.05 ? String(Math.round(n)) : n.toFixed(1));

  function node(measure) { return document.getElementById("loop-ring-node-" + measure); }

  function build() {
    if (ring) return ring;
    ring = document.querySelector("#circularity .loop-ring, .loop-ring");
    if (!ring) return null;
    ring.classList.add("loop-ring--live");
    ring.removeAttribute("aria-hidden");
    ring.setAttribute("role", "group");
    ring.setAttribute("aria-label", "Loop ring: what each investment sends back");
    Array.from(ring.children).forEach((child) => {
      if (!child.id || !child.id.startsWith("loop-ring-node-")) child.setAttribute("aria-hidden", "true");
    });
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("class", "loop-flow-lines");
    svg.setAttribute("viewBox", "0 0 100 100");
    svg.setAttribute("aria-hidden", "true");
    lines = {};
    MEASURES.forEach((m) => {
      const [x, y] = SPOTS[m];
      lines[m] = ["now", "plan"].map((kind) => {
        const line = document.createElementNS(NS, "line");
        line.setAttribute("x1", x);
        line.setAttribute("y1", y);
        line.setAttribute("x2", 50);
        line.setAttribute("y2", 50);
        line.setAttribute("class", "loop-flow loop-flow--" + kind + " loop-flow--" + m);
        svg.append(line);
        return line;
      });
      const label = document.createElement("span");
      label.className = "loop-ring-label";
      node(m).append(label);
      node(m).setAttribute("tabindex", "0");
      node(m).setAttribute("role", "button");
    });
    ring.prepend(svg);
    return ring;
  }

  const width = (units, need) => (units <= 0 ? 0 : Math.min(9, 1 + (8 * units) / Math.max(1, need)));

  // state: ring_state(); preview: preview_split() or null.
  function update(state, preview) {
    if (!build() || !state) return;
    shown = { state, preview };
    MEASURES.forEach((m) => {
      const now = state.measures[m].supply;
      const after = preview ? preview.supply[m] : now;
      const [solid, dashed] = lines[m];
      solid.setAttribute("stroke-width", width(now, state.need));
      dashed.setAttribute("stroke-width", after > now + 0.05 ? width(after, state.need) : 0);
      const text = after > now + 0.05 ? fmt(now) + " → " + fmt(after) : fmt(now);
      const label = node(m).querySelector(".loop-ring-label");
      label.textContent = text + "/cycle";
      node(m).setAttribute("aria-label", state.measures[m].label + ": " + state.measures[m].count +
        " owned, sending back " + text + " units a cycle");
    });
  }

  window.LoopRing = { MEASURES, build, update, node, fmt, element: () => ring, last: () => shown };
})();
