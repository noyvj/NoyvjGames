// R4-SO-6: the trade map in the Overview: one dot per world, one arrow per route, thicker for bigger flows, and the
// same facts as a list underneath for anyone who does not want the picture.
(function () {
  "use strict";
  const ft = window.SolFt;
  const ui = window.SolUI;
  const NS = "http://www.w3.org/2000/svg";
  const svg = (tag, attrs) => {
    const node = document.createElementNS(NS, tag);
    Object.entries(attrs || {}).forEach(([k, v]) => node.setAttribute(k, v));
    return node;
  };
  let last = "";

  function draw(data) {
    const picture = svg("svg", { viewBox: "0 0 320 250", class: "ft-trade-svg", role: "img", "aria-label": "Trade map. The routes are listed below." });
    const marker = svg("marker", { id: "ft-arrow", viewBox: "0 0 10 10", refX: "9", refY: "5", markerWidth: "9", markerHeight: "9", markerUnits: "userSpaceOnUse", orient: "auto" });
    marker.append(svg("path", { d: "M0 0 L10 5 L0 10 z", fill: "currentColor" }));
    const defs = svg("defs");
    defs.append(marker);
    picture.append(defs);
    const at = {};
    data.worlds.forEach((world, i) => {
      const angle = (i / data.worlds.length) * 2 * Math.PI - Math.PI / 2;
      at[world.key] = [160 + 105 * Math.cos(angle), 125 + 92 * Math.sin(angle)];
    });
    data.flows.forEach((flow) => {
      const [x1, y1] = at[flow.from];
      const [x2, y2] = at[flow.to];
      const length = Math.hypot(x2 - x1, y2 - y1) || 1;
      const [ux, uy] = [(x2 - x1) / length, (y2 - y1) / length];
      const side = 4; // two-way pairs sit beside each other
      picture.append(svg("line", {
        x1: x1 + ux * 14 - uy * side, y1: y1 + uy * 14 + ux * side, x2: x2 - ux * 14 - uy * side, y2: y2 - uy * 14 + ux * side,
        stroke: "currentColor", "stroke-width": String(1 + Math.min(flow.routes, 14) * 0.6), "stroke-linecap": "round", "marker-end": "url(#ft-arrow)",
      }));
    });
    data.worlds.forEach((world) => {
      const [x, y] = at[world.key];
      picture.append(svg("circle", { cx: x, cy: y, r: 10, fill: world.open ? "#6fb3ff" : "none", stroke: "currentColor", "stroke-dasharray": world.open ? "" : "3 3" }));
      const label = svg("text", { x: x, y: y + (y > 125 ? 24 : -15), "text-anchor": "middle", fill: "currentColor", "font-size": "11" });
      label.textContent = world.name;
      picture.append(label);
    });
    const names = Object.fromEntries(data.worlds.map((w) => [w.key, w.name]));
    const list = ft.el("ul", { class: "ft-trade-list" }, data.flows.map((f) =>
      ft.el("li", { text: names[f.from] + " ships " + f.cargo + " to " + names[f.to] + ": " + f.routes + (f.routes > 1 ? " routes" : " route") + ", +" + f.rate + "% ecology a second" })));
    return [ft.heading("Trade map"), picture, data.flows.length ? list : ft.para("No trade routes yet.", "ft-note")];
  }

  ui.ready.then(() => {
    // R4-SO-10: finished worlds as one quiet line in the Overview (on by default).
    ui.addSetting("sol-collapse-done", "Collapse finished worlds in the Overview", true, (on) => ui.call("ui_set_collapse", on));
    ui.call("ui_set_collapse", ui.get("sol-collapse-done", true));
    const panel = document.getElementById("overview-panel");
    const box = ft.el("div", { id: "ft-trade-map", class: "section", hidden: "" });
    panel.parentNode.insertBefore(box, panel);
    const update = () => {
      box.hidden = panel.hidden;
      if (panel.hidden) return;
      const data = ft.read("trade");
      const json = JSON.stringify(data);
      if (json === last) return;
      last = json;
      box.replaceChildren(...draw(data));
    };
    new MutationObserver(update).observe(panel, { attributes: true, attributeFilter: ["hidden"] });
    ft.every(update);
    update();
  });
})();
