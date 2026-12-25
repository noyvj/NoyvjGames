/* R4-PC-29: forest anomalies. Two pictures of one plot with one change: spot it and file it. */
(function () {
  "use strict";
  const grove = window.CanopyGrove;
  if (!grove) return;
  const PLACES = "ABCD";
  const name = (i) => PLACES[i % 4] + (Math.floor(i / 4) + 1);
  const COLOURS = [["#3f8f4a", "#2f6b37"], ["#b9772f", "#8a5520"]];

  function drawItem(item, cx, cy) {
    const el = grove.el;
    const [a, b] = COLOURS[item.tint];
    const parts = {
      pine: () => [el("rect", { x: -3, y: 8, width: 6, height: 10, fill: "#6b4a2c" }), el("polygon", { points: "0,-20 14,10 -14,10", fill: a }), el("polygon", { points: "0,-20 0,10 -14,10", fill: b })],
      oak: () => [el("rect", { x: -3, y: 4, width: 6, height: 14, fill: "#6b4a2c" }), el("circle", { cx: 0, cy: -5, r: 14, fill: a }), el("circle", { cx: -6, cy: 0, r: 8, fill: b })],
      bush: () => [el("circle", { cx: -7, cy: 8, r: 9, fill: b }), el("circle", { cx: 6, cy: 8, r: 10, fill: a })],
      rock: () => [el("polygon", { points: "-14,16 -9,2 3,-2 14,8 12,16", fill: item.tint ? "#8d8173" : "#8b9097" })],
      mushroom: () => [el("rect", { x: -3, y: 4, width: 6, height: 12, fill: "#eadfc8" }), el("path", { d: "M-13 6 Q0 -14 13 6 Z", fill: item.tint ? "#c9862f" : "#b3392f" })],
      stump: () => [el("rect", { x: -9, y: 2, width: 18, height: 15, fill: item.tint ? "#8a5520" : "#6b4a2c" }), el("ellipse", { cx: 0, cy: 2, rx: 9, ry: 4, fill: "#c99d66" })],
      flower: () => [el("line", { x1: 0, y1: 17, x2: 0, y2: 0, stroke: "#3f8f4a", "stroke-width": 3 }), el("circle", { cx: 0, cy: -2, r: 7, fill: item.tint ? "#f2b134" : "#8c6ff0" }), el("circle", { cx: 0, cy: -2, r: 2.5, fill: "#fff" })],
      lantern: () => [el("rect", { x: -7, y: -4, width: 14, height: 18, rx: 3, fill: "#333" }), el("rect", { x: -4, y: 0, width: 8, height: 10, fill: item.tint ? "#8fd3ff" : "#ffd166" }), el("path", { d: "M-5 -4 Q0 -14 5 -4", fill: "none", stroke: "#333", "stroke-width": 2 })],
    };
    const g = el("g", { transform: "translate(" + cx + " " + cy + ")" + (item.flipped ? " rotate(180)" : "") });
    g.append(...parts[item.kind]());
    if (item.eyes) g.append(el("circle", { cx: -4, cy: 4, r: 3, fill: "#fff" }), el("circle", { cx: 4, cy: 4, r: 3, fill: "#fff" }), el("circle", { cx: -4, cy: 4, r: 1.4, fill: "#000" }), el("circle", { cx: 4, cy: 4, r: 1.4, fill: "#000" }));
    return g;
  }

  function picture(items, label, clickable, state) {
    const el = grove.el;
    const words = items.map((item, i) => (item ? name(i) + " " + (item.tint ? "amber " : "") + item.kind + (item.flipped ? " upside down" : "") + (item.eyes ? " with eyes" : "") : null)).filter(Boolean).join(", ");
    const svg = el("svg", { viewBox: "0 0 240 180", width: 240, class: "anomaly-scene", role: "img", "aria-label": label + ": " + words });
    svg.append(el("rect", { width: 240, height: 180, rx: 10, fill: "#25331f" }));
    items.forEach((item, i) => {
      const cx = 30 + (i % 4) * 60, cy = 30 + Math.floor(i / 4) * 60;
      if (item) svg.append(drawItem(item, cx, cy));
      if (clickable) {
        const hit = el("rect", { x: cx - 29, y: cy - 29, width: 58, height: 58, class: "panel-hit" + (state.place === i ? " anomaly-found" : ""), "data-place": i });
        hit.addEventListener("click", () => { grove.call("anomaly_pick", i); grove.refresh(); });
        svg.append(hit);
      }
    });
    return el("figure", { class: "anomaly-figure" }, el("figcaption", { text: label }), svg);
  }

  grove.register({
    id: "anomaly", order: 60, icon: "\uD83D\uDC41\uFE0F", title: "Forest anomalies",
    render(body) {
      const el = grove.el;
      const state = grove.json("anomaly_json");
      body.append(el("p", { text: "Pair " + state.number + ". One thing differs between the pictures. Tap it in the Now picture, or use the place buttons." }));
      body.append(el("div", { class: "grove-row" }, picture(state.before, "Before", false, state), picture(state.now, "Now", true, state)));
      body.append(el("div", { class: "anomaly-places" }, ...state.now.map((_item, i) => grove.button((state.tried.includes(i) ? "\u2717" : "") + name(i),
        () => { grove.call("anomaly_pick", i); grove.refresh(); }, { id: "place-" + i, disabled: state.found || state.tried.includes(i) }))));
      body.append(el("p", { role: "status", text: state.found ? "Found at " + name(state.place) + ": " + state.change + ". Filed." : state.tried.length ? "Nothing changed there. Look again." : "" }));
      if (state.found) body.append(grove.button("Next pair", () => { grove.call("anomaly_next"); grove.refresh(); }, { id: "anomaly-next" }));
      body.append(el("p", { class: "grove-count", text: "Anomalies found: " + state.solved }),
        el("ul", { class: "grove-list-plain" }, ...state.catalogue.map((c) => el("li", { text: c.filed ? "\u2611 " + c.name : "\u2610 ???" }))));
    },
  });
})();
