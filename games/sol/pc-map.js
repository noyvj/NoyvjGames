// Desktop: the Overview as a star chart. Mouse wheel zooms, drag pans (arrow keys and + - 0 do the same), and
// picking a world opens its panel beside the map. The old cards stay one tab away.
(function () {
  "use strict";
  const ui = window.SolUI;
  const { el, byId } = ui;
  const NS = "http://www.w3.org/2000/svg";
  // world: [orbit radius, angle in degrees, disc radius, colour]
  const PLACES = {
    Venus: [105, 200, 15, "#e0a04a"], Earth: [170, 325, 17, "#4a90d9"], Moon: [170, 325, 8, "#c9c9d2"],
    Mars: [235, 40, 14, "#d2603f"], AsteroidBelt: [295, 150, 11, "#9b8f80"], JupiterMoons: [365, 255, 27, "#c9a070"],
    SaturnMoons: [440, 75, 23, "#d9c27a"], Pluto: [505, 5, 9, "#b9c4d6"],
  };
  const HOME = [-560, -560, 1120, 1120];
  let box = HOME.slice();
  let selected = "Earth";
  const nodes = {};

  const make = (tag, attrs) => {
    const node = document.createElementNS(NS, tag);
    Object.entries(attrs || {}).forEach(([k, v]) => node.setAttribute(k, v));
    return node;
  };
  const position = (key) => {
    const [radius, angle] = PLACES[key];
    const a = (angle * Math.PI) / 180;
    const x = radius * Math.cos(a);
    const y = radius * Math.sin(a);
    return key === "Moon" ? [x + 34, y - 30] : [x, y];
  };

  const svg = make("svg", { id: "sol-map-svg", viewBox: box.join(" "), role: "group", "aria-label": "Star chart of the solar system", tabindex: "0" });
  const detail = el("aside", { id: "sol-map-detail", "aria-live": "polite" });
  const view = () => svg.setAttribute("viewBox", box.join(" "));

  function zoom(factor, fx, fy) {
    const width = Math.max(180, Math.min(1500, box[2] * factor));
    const real = width / box[2];
    box = [box[0] + box[2] * fx * (1 - real), box[1] + box[3] * fy * (1 - real), width, width];
    view();
  }
  function pan(dx, dy) {
    box[0] = Math.max(-900, Math.min(900 - box[2], box[0] + dx));
    box[1] = Math.max(-900, Math.min(900 - box[3], box[1] + dy));
    view();
  }
  // Fraction of the viewBox under a pointer (the chart is square and centred in its element).
  const size = () => { const r = svg.getBoundingClientRect(); const s = Math.min(r.width, r.height) || 1; return { r, s }; };
  const fraction = (e) => { const { r, s } = size(); return [(e.clientX - r.left - (r.width - s) / 2) / s, (e.clientY - r.top - (r.height - s) / 2) / s]; };

  function draw() {
    svg.append(make("circle", { r: 34, class: "sol-map-sun" }));
    const sun = make("text", { y: 56, class: "sol-map-label" });
    sun.textContent = "Sun";
    svg.append(sun);
    Object.entries(PLACES).forEach(([key, [radius, , disc, colour]]) => {
      if (key !== "Moon") svg.append(make("circle", { r: radius, class: key === "AsteroidBelt" ? "sol-map-belt" : "sol-map-orbit" }));
      const [x, y] = position(key);
      const g = make("g", { class: "sol-map-world", transform: "translate(" + x + "," + y + ")", role: "button", tabindex: "0", "data-world": key });
      const ring = make("circle", { r: disc + 5, class: "sol-map-progress", pathLength: "100", transform: "rotate(-90)" });
      const here = make("circle", { r: disc + 11, class: "sol-map-here" });
      const label = make("text", { y: key === "Moon" ? -disc - 12 : disc + 26, class: "sol-map-label" });
      g.append(here, ring, make("circle", { r: disc, fill: colour }), label);
      if (key === "SaturnMoons") g.append(make("ellipse", { rx: disc + 14, ry: 7, class: "sol-map-rings", transform: "rotate(-18)" }));
      nodes[key] = { g, ring, here, label };
      svg.append(g);
    });
  }

  function refresh() {
    const frame = svg.closest(".pc-window-frame");
    if (!frame || frame.hidden) return;
    const worlds = ui.data().worlds;
    worlds.forEach((world) => {
      const node = nodes[world.key];
      node.g.classList.toggle("sol-map-locked", !world.unlocked);
      node.g.classList.toggle("sol-map-selected", world.key === selected);
      node.g.setAttribute("aria-pressed", String(world.key === selected));
      node.ring.setAttribute("stroke-dasharray", Math.floor(world.terraform) + " 100");
      node.here.style.display = world.current ? "" : "none";
      node.label.textContent = world.name + (world.current ? " (here)" : world.unlocked ? "" : " (locked)");
      node.g.setAttribute("aria-label", node.label.textContent + ", terraformed " + Math.floor(world.terraform) + "%");
    });
    const world = worlds.find((w) => w.key === selected);
    const focused = detail.contains(document.activeElement);
    detail.textContent = "";
    detail.append(el("h3", { text: world.name }));
    if (!world.unlocked) {
      detail.append(el("p", { text: "Locked. Research opens this world." }));
      return;
    }
    [world.resource + ": " + Math.floor(world.count).toLocaleString("en-US") + " (+" + Math.round(world.rate * 10) / 10 + " per second)",
      "Ecology " + Math.round(world.ecology) + "%", "Terraforming " + Math.floor(world.terraform) + "%",
      world.generators + " × " + world.generatorName + ", " + world.recyclers + " Recyclers",
      world.routes + " trade route(s)"].forEach((line) => detail.append(el("p", { text: line })));
    const go = el("button", { type: "button", class: "secondary", id: "sol-map-travel",
      text: world.current ? "Here" : "Travel", "aria-label": world.current ? "You are on " + world.name : "Travel to " + world.name, onclick: () => { ui.call("ui_travel", world.key); refresh(); } });
    go.disabled = world.current;
    detail.append(go);
    if (focused && !go.disabled) go.focus();
  }

  // Data refreshes leave a pressed button alone, so a click is never lost between mousedown and mouseup.
  let holding = false;
  detail.addEventListener("pointerdown", () => { holding = true; });
  window.addEventListener("pointerup", () => { setTimeout(() => { holding = false; }, 0); });

  const select = (key) => { selected = key; refresh(); };

  let drag = null;
  svg.addEventListener("wheel", (e) => {
    e.preventDefault();
    const [fx, fy] = fraction(e);
    zoom(e.deltaY > 0 ? 1.15 : 1 / 1.15, fx, fy);
  }, { passive: false });
  svg.addEventListener("pointerdown", (e) => {
    if (e.button !== 0) return;
    drag = { x: e.clientX, y: e.clientY, moved: false, world: e.target.closest("[data-world]") };
    svg.setPointerCapture(e.pointerId);
  });
  svg.addEventListener("pointermove", (e) => {
    if (!drag) return;
    const dx = e.clientX - drag.x;
    const dy = e.clientY - drag.y;
    if (!drag.moved && Math.hypot(dx, dy) < 5) return;
    drag.moved = true;
    const k = box[2] / size().s;
    pan(-dx * k, -dy * k);
    drag.x = e.clientX;
    drag.y = e.clientY;
  });
  svg.addEventListener("pointerup", () => {
    if (drag && !drag.moved && drag.world) select(drag.world.getAttribute("data-world"));
    drag = null;
  });
  svg.addEventListener("keydown", (e) => {
    const world = e.target.closest("[data-world]");
    const step = box[2] / 10;
    const moves = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, -step], ArrowDown: [0, step] };
    if (world && (e.key === "Enter" || e.key === " ")) select(world.getAttribute("data-world"));
    else if (moves[e.key]) pan(...moves[e.key]);
    else if (e.key === "+" || e.key === "=") zoom(1 / 1.25, 0.5, 0.5);
    else if (e.key === "-") zoom(1.25, 0.5, 0.5);
    else if (e.key === "0") { box = HOME.slice(); view(); }
    else return;
    e.preventDefault();
    e.stopPropagation();
  });

  ui.ready.then(() => {
    const panel = byId("overview-panel");
    const frame = panel.closest(".pc-window-frame");
    if (!frame) return;
    draw();
    const tabs = el("div", { class: "sol-tabs sol-map-tabs", role: "tablist" });
    const pick = (name) => {
      frame.classList.toggle("sol-map-on", name === "Map");
      tabs.querySelectorAll('[role="tab"]').forEach((b) => b.setAttribute("aria-selected", String(b.textContent === name)));
      refresh();
    };
    ["Map", "Cards"].forEach((name) => tabs.append(el("button", { type: "button", role: "tab", class: "secondary", text: name, onclick: () => pick(name) })));
    const tool = (text, label, run) => tabs.append(el("button", { type: "button", class: "secondary sol-map-tool", text, "aria-label": label, title: label, onclick: run }));
    tool("+", "Zoom in", () => zoom(1 / 1.25, 0.5, 0.5));
    tool("−", "Zoom out", () => zoom(1.25, 0.5, 0.5));
    tool("⟲", "Show the whole system", () => { box = HOME.slice(); view(); });
    // Added after the panel so the panel stays the frame's second child (the docking code reads it there).
    frame.append(el("div", { class: "sol-map" }, [tabs, el("div", { class: "sol-map-body" }, [svg, detail])]));
    pick("Map");
    new MutationObserver(() => {
      if (frame.hidden) return;
      const current = ui.data().worlds.find((w) => w.current);
      if (current) selected = current.key;
      refresh();
    }).observe(frame, { attributes: true, attributeFilter: ["hidden"] });
    setInterval(() => { if (!holding && !drag) refresh(); }, 1000);
  });
})();
