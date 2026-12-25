/* R4-PC-30: a cross-section of one plot: the tree, its roots, the soil layers and any burrows (drawn, not to scale). */
(function () {
  "use strict";
  const grove = window.CanopyGrove;
  if (!grove) return;
  let chosen = null;
  const LAYERS = [["O", 120, 14, "#5b4326"], ["A", 134, 34, "#3b2a1a"], ["E", 168, 24, "#8d7f68"], ["B", 192, 46, "#8a4f2a"], ["C", 238, 40, "#9c8a6c"], ["R", 278, 32, "#5d6066"]];
  const DEPTHS = [0, 152, 182, 218, 262];

  function draw(data) {
    const el = grove.el;
    const svg = el("svg", { viewBox: "0 0 360 312", class: "grove-section", role: "img", "aria-label": "Cross-section of plot " + data.label + ". " + data.notes.join(" ") });
    svg.append(el("rect", { width: 360, height: 122, fill: "#a9c9d8" }));
    LAYERS.forEach(([code, y, h, colour]) => {
      svg.append(el("rect", { x: 0, y, width: 360, height: h, fill: code === "A" && data.soil_dip ? "#7a6a52" : colour }));
      svg.append(el("text", { x: 8, y: y + Math.min(h, 26) / 2 + 5, fill: "#fff", "font-size": 13, "font-weight": 700, text: code }));
    });
    const standing = data.depth > 0;
    if (standing) {
      const size = Math.min(70, 30 + data.rings * 4);
      svg.append(el("rect", { x: 174, y: 122 - size, width: 12, height: size, fill: "#6b4a2c" }),
        el("circle", { cx: 180, cy: 122 - size, r: size * 0.55, fill: "#3f7d45" }));
      const deep = DEPTHS[data.depth];
      [[-70, 0.7], [-30, 0.9], [0, 1], [34, 0.85], [76, 0.65]].forEach(([dx, share]) => {
        const end = 122 + (deep - 122) * share;
        svg.append(el("path", { d: "M180 124 Q " + (180 + dx * 0.7) + " " + (124 + (end - 124) * 0.3) + " " + (180 + dx) + " " + end, fill: "none", stroke: "#d9bd8c", "stroke-width": 3.5, "stroke-linecap": "round" }));
      });
    } else {
      svg.append(el("rect", { x: 168, y: 108, width: 24, height: 16, fill: "#6b4a2c" }), el("ellipse", { cx: 180, cy: 108, rx: 12, ry: 4, fill: "#c99d66" }),
        el("path", { d: "M176 124 Q 160 140 150 158 M184 124 Q 202 138 212 156", fill: "none", stroke: "#a8987a", "stroke-width": 2, "stroke-dasharray": "4 4" }));
    }
    if (data.wild) {
      svg.append(el("path", { d: "M300 120 C 296 150 272 148 268 168 C 264 190 292 196 300 182", fill: "none", stroke: "#14100c", "stroke-width": 12, "stroke-linecap": "round" }),
        el("ellipse", { cx: 292, cy: 182, rx: 20, ry: 13, fill: "#14100c" }), el("circle", { cx: 287, cy: 179, r: 2, fill: "#ffd166" }), el("circle", { cx: 297, cy: 179, r: 2, fill: "#ffd166" }));
    }
    return svg;
  }

  grove.register({
    id: "section", order: 70, icon: "\uD83E\uDEB1", title: "Under the plot",
    render(body) {
      const el = grove.el;
      if (chosen === null) chosen = grove.json("plot_views_json").selected;
      body.append(el("p", { text: "Pick a plot to look beneath it." }), grove.plotPicker(chosen, (index) => { chosen = index; grove.refresh(); }, "section-plot"));
      const data = chosen === null ? null : grove.json("cross_section_json", chosen);
      if (!data) return;
      body.append(draw(data), el("p", { role: "status", text: "Plot " + data.label + ": " + data.notes.join(" ") }),
        el("ul", { class: "grove-list-plain" }, ...data.layers.map((l) => el("li", { text: l.code + " \u2014 " + l.name + ": " + l.text }))),
        el("p", { class: "species-note" }, "Drawing is not to scale. Layer names: ",
          el("a", { href: "https://en.wikipedia.org/wiki/Soil_horizon", target: "_blank", rel: "noopener", text: "Wikipedia, Soil horizon" }), "."),
        el("p", { class: "grove-count", text: "Plots looked under: " + data.looked + " of " + data.total }));
    },
  });
})();
