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

// R4-SO-2: the orbital depot.
(function () {
  "use strict";
  const ft = window.SolFt;
  let amount = "50";

  ft.register({
    id: "depot", title: "Depot", group: "Trade", about: "Park surplus, draw it on another world",
    render(body, data, act) {
      if (!data.open) {
        body.append(ft.para("Open a second world first: the depot moves cargo between worlds."));
        return;
      }
      body.append(ft.para("Cargo: " + data.cargo + " of " + data.cap + ". A shipment keeps " + data.keep + "% of what you park."),
        ft.meter(data.cargo, data.cap, "Depot fill"));
      body.append(ft.el("div", { class: "ft-row", role: "group", "aria-label": "How much at a time" },
        ["10", "50", "all"].map((a) => ft.button(a === "all" ? "All" : a, () => { amount = a; ft.show("depot"); }, { key: "amount-" + a, pressed: amount === a }))));
      data.worlds.forEach((w) => body.append(ft.card([
        ft.para(w.name + ": " + w.have + " " + w.resource),
        ft.el("div", { class: "ft-row" }, [
          ft.button("Park", () => act("park", w.key + ":" + amount), { key: "park-" + w.key, disabled: w.have < 1, title: "Send " + w.resource + " to the depot" }),
          ft.button("Draw", () => act("draw", w.key + ":" + amount), { key: "draw-" + w.key, disabled: data.cargo <= 0, title: "Take cargo as " + w.resource }),
        ]),
      ])));
      if (!data.maxed) body.append(ft.button("Enlarge (" + data.upgrade + " Iron)", () => act("upgrade"), { key: "enlarge", disabled: !data.canUpgrade }));
    },
  });
})();

// R4-PS-26: transfer windows. Distances are read from Wikidata when you first open this (nothing about you is sent);
// the stored figures are used if it cannot be reached.
(function () {
  "use strict";
  const ft = window.SolFt;
  const IDS = { Q313: "Venus", Q111: "Mars", Q596: "Ceres", Q319: "Jupiter", Q193: "Saturn", Q339: "Pluto" };
  const UNITS = { Q1811: 1, Q828224: 1 / 149597870.7 };
  let asked = false;

  function fetchDistances() {
    asked = true;
    const query = "SELECT ?item ?v ?unit WHERE { VALUES ?item {" + Object.keys(IDS).map((q) => "wd:" + q).join(" ") +
      "} ?item p:P2233/psv:P2233 [wikibase:quantityAmount ?v; wikibase:quantityUnit ?unit]. }";
    fetch("https://query.wikidata.org/sparql?format=json&query=" + encodeURIComponent(query))
      .then((response) => (response.ok ? response.json() : Promise.reject(new Error("bad answer"))))
      .then((data) => {
        const found = {};
        data.results.bindings.forEach((row) => {
          const name = IDS[row.item.value.split("/").pop()];
          const factor = UNITS[row.unit.value.split("/").pop()];
          if (name && factor) found[name] = Number(row.v.value) * factor;
        });
        ft.act("windows", "distances", Object.entries(found).map(([k, v]) => k + "=" + v).join(";"));
      })
      .catch(() => { /* the stored figures stand */ });
  }

  ft.register({
    id: "windows", title: "Windows", group: "Trade", about: "Time a launch so the planets line up",
    render(body, data, act) {
      if (!asked) fetchDistances();
      body.append(ft.para("Leave Earth on a day when the destination leads by the right angle. A booked window makes depot shipments keep 85%."),
        ft.el("div", { class: "ft-row", role: "group", "aria-label": "Destination" }, data.destinations.map((d) =>
          ft.button(d, () => act("to", d), { key: "to-" + d, pressed: data.to === d }))),
        ft.para("Distance from the Sun: " + data.au + " AU (" + (data.live ? "read from Wikidata" : "stored figure") + "). Flight: " +
          data.flight + " days. A window every " + data.cycle + " days or so."),
        ft.para("Day " + data.day + ". " + data.to + " leads by " + data.lead + "°; it needs to lead by " + data.need + "° (within " + data.limit + "°)."),
        ft.para(Math.abs(data.gap) <= data.limit ? "Window open." : "Off by " + Math.abs(data.gap) + "°.", Math.abs(data.gap) <= data.limit ? "ft-text ft-open" : "ft-text"),
        ft.el("div", { class: "ft-row", role: "group", "aria-label": "Move the departure day" }, data.steps.map((s) =>
          ft.button((s > 0 ? "+" : "") + s, () => act("step", s), { key: "step" + s }))),
        ft.el("div", { class: "ft-row" }, [
          ft.button("Fuel", () => act("fuel"), { key: "fuel", pressed: data.extra, title: "Extra fuel widens the window to 15 degrees, for " + data.fuel + " Iron" }),
          ft.button("Book", () => act("book"), { key: "book" }),
        ]),
        ft.para("Booked shipments left: " + data.booked + ". Circles and day-0 positions are simplified for the game.", "ft-note"),
        ft.el("a", { href: "https://www.wikidata.org/wiki/Property:P2233", target: "_blank", rel: "noopener", text: "Source: Wikidata" }));
    },
  });
})();
