/* R4-PC-5: the Valley Map. Every short forest you finish restores one patch of a painted valley. */
(function () {
  "use strict";
  const grove = window.CanopyGrove;
  if (!grove) return;
  /* Twelve patches, west to east and down the two sides of the river, as points in a 480 by 300 painting. */
  const SHAPES = [
    "14,206 92,190 110,236 40,262", "96,188 180,196 176,240 114,236", "186,198 270,184 292,230 182,240", "282,182 372,192 388,238 298,230",
    "382,190 468,176 470,240 394,238", "20,268 112,244 140,292 30,296", "128,244 244,248 232,294 146,292", "256,246 380,246 400,292 244,294",
    "392,248 470,248 470,294 408,294", "40,150 150,132 168,180 92,182", "164,134 300,122 322,176 182,184", "316,124 440,140 462,170 336,178",
  ];
  const CELL = { rock: ["\uD83E\uDEA8", "Rock"], bramble: ["\uD83E\uDD40", "Brambles: clear"], soil: ["\u00B7", "Bare soil: plant"], sapling: ["\uD83C\uDF31", "Sapling: water"], young: ["\uD83C\uDF3F", "Young tree: water"], grown: ["\uD83C\uDF33", "Grown tree"] };

  function painting(state) {
    const el = grove.el;
    const svg = el("svg", { viewBox: "0 0 480 300", class: "grove-section valley-map", role: "img", "aria-label": "Valley map: " + state.done.length + " of " + state.names.length + " patches restored." });
    const gradient = el("linearGradient", { id: "valley-sky", x1: 0, y1: 0, x2: 0, y2: 1 }, el("stop", { offset: "0", "stop-color": "#f3c98b" }), el("stop", { offset: "1", "stop-color": "#a8cbe0" }));
    svg.append(el("defs", null, gradient), el("rect", { width: 480, height: 300, fill: "url(#valley-sky)" }),
      el("circle", { cx: 390, cy: 46, r: 22, fill: "#fff3c4" }),
      el("path", { d: "M0 130 Q70 62 150 108 Q220 50 310 100 Q390 66 480 118 V300 H0 Z", fill: "#7d8f7a" }),
      el("path", { d: "M0 160 Q110 110 230 122 Q360 100 480 146 V300 H0 Z", fill: "#a39470" }),
      el("path", { d: "M250 118 C 220 160 190 170 196 190 C 206 214 300 222 250 300 L 232 300 C 260 236 170 226 164 196 C 160 166 222 152 250 118 Z", fill: "#5b93b5" }));
    SHAPES.forEach((points, i) => {
      const restored = state.done.includes(i);
      const xy = points.split(" ").map((p) => p.split(",").map(Number));
      const cx = xy.reduce((s, p) => s + p[0], 0) / xy.length, cy = xy.reduce((s, p) => s + p[1], 0) / xy.length;
      const shape = el("polygon", { points, fill: restored ? (i % 2 ? "#4f8a4c" : "#3f7a48") : "#9a7b55", stroke: i === state.patch ? "#fff" : "#5d4a33", "stroke-width": i === state.patch ? 4 : 1.5, class: "valley-patch" });
      shape.addEventListener("click", () => { grove.call("valley_open", i); grove.refresh(); });
      svg.append(shape);
      if (restored) [[-16, 4], [2, -6], [18, 8]].forEach(([dx, dy]) => svg.append(el("path", { d: "M" + (cx + dx) + " " + (cy + dy - 10) + " l7 14 h-14 z", fill: "#23562f" })));
      else svg.append(el("text", { x: cx, y: cy + 4, "text-anchor": "middle", "font-size": 11, fill: "#fff", text: String(i + 1) }));
    });
    return svg;
  }

  grove.register({
    id: "valley", order: 160, icon: "\uD83C\uDFDE\uFE0F", title: "Valley Map",
    render(body) {
      const el = grove.el;
      const state = grove.json("valley_json");
      body.append(el("p", { class: "grove-count", text: "Patches restored: " + state.done.length + " of " + state.names.length }), painting(state),
        el("div", { class: "grove-row" }, ...state.names.map((name, i) => grove.button((state.done.includes(i) ? "\u2713 " : "") + (i + 1),
          () => { grove.call("valley_open", i); grove.refresh(); }, { id: "patch-" + i, "aria-pressed": String(i === state.patch), "aria-label": name + (state.done.includes(i) ? ", restored" : "") }))),
        el("h3", { text: state.names[state.patch] }),
        el("p", { text: "Give every open square a grown tree. Tap a square to clear brambles, plant, or water. You have " + state.actions + " of 3 actions left in season " + state.season + ". Grown trees seed the bare soil beside them when the season ends." }),
        el("div", { class: "grove-plots valley-board", style: "grid-template-columns: repeat(" + state.width + ", minmax(0, 1fr))" }, ...state.cells.map((cell, i) =>
          grove.button(CELL[cell][0], () => { grove.call("valley_act", i); grove.refresh(); },
            { id: "cell-" + i, class: "secondary grove-button valley-" + cell, "aria-label": "Square " + (i + 1) + ". " + CELL[cell][1] }))),
        el("div", { class: "grove-row" }, grove.button("End the season", () => { grove.call("valley_season"); grove.refresh(); }, { id: "valley-season", disabled: state.restored }),
          grove.button("Start this patch again", () => { grove.call("valley_open", state.patch); grove.refresh(); }, { id: "valley-again" })),
        el("p", { role: "status", text: state.restored ? state.names[state.patch] + " is restored. Look at the map." : "" }));
    },
  });
})();
