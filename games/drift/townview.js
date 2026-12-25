// I-7, Desktop boot only (pc.js loads it): the Town view, a richer picture of the region than the skyline banner.
// Homes, learning centres, works depots and community spaces stand on streets; dots (each a group of people, never
// one person) travel from the arrival point along the roads to the homes that house them. Those covered by other
// capacity (the same total that strain counts) go to a learning centre or works depot; only the real shortfall waits
// at the reception hall. Pan and zoom by mouse, wheel, buttons or keyboard; the light follows the
// round (or is chosen by hand); nothing is timed. Reduce Motion, lite mode and Animation speed "Off" show the dots
// already at their doors. It only reads: drift_visuals.py hands over the numbers (townview_data / driftTownView).
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc") return;

  const NS = "http://www.w3.org/2000/svg";
  const W = 1200, H = 720, ROAD_Y = 360, GATE_X = 20, MIN_VIEW = 300;
  const STREETS = [230, 420, 610, 800, 990];
  const HALL = { x: 90, y: 250 };
  const MAX_DOTS = 16, TRAVEL_MS = 2600, STAGGER_MS = 130;
  const LIGHT_KEY = "drift-townview-light";
  // name, sky, ground, wash over the town, wash opacity, lamps and windows lit
  const PHASES = [
    ["Morning", "#f3d9b1", "#7f9a6b", "#ffb36b", 0.1, false],
    ["Midday", "#bfe0f2", "#87a873", "#ffffff", 0, false],
    ["Evening", "#e79a78", "#6d7f5e", "#b0473d", 0.22, true],
    ["Night", "#141c36", "#2f3f3a", "#0b1234", 0.5, true],
  ];

  function plots(rows) {
    const out = [];
    for (const street of STREETS) {
      for (const dy of rows) for (const dx of [-50, 50]) out.push({ street: street, x: street + dx, y: ROAD_Y + dy });
    }
    return out;
  }
  const HOME_PLOTS = plots([-80, 80, -160, 160]);
  const SCHOOL_PLOTS = plots([-250]);
  const DEPOT_PLOTS = plots([250]);
  const COMMUNITY_PLOTS = [325, 515, 705, 895, 1085].map((x) => ({ x: x, y: ROAD_Y - 38 }));

  let data = null;
  let view = { x: 0, y: 0, w: W };
  let buildings = [];   // {name, detail, x, y}
  let selected = -1;
  let dots = [];        // {node, path, start}
  let frame = 0;
  let ui = null;
  let past = null;      // R4-DRPC-8: the numbers of an earlier round while the timeline shows it
  const HALF = { hall: [58, 40], home: [38, 40], school: [42, 36], depot: [46, 30], community: [28, 22] };

  // ---- the numbers, turned into a town (also used by the tests) ------------------------------
  function layout(d) {
    const homeCount = Math.min(HOME_PLOTS.length, Math.ceil(d.housing / 10));
    const places = homeCount ? d.housing / homeCount : 0;
    const housed = Math.min(d.total_arrivals, d.housing);
    const homes = HOME_PLOTS.slice(0, homeCount).map((p, i) => Object.assign({
      places: places, people: Math.max(0, Math.min(places, housed - i * places)),
    }, p));
    const covered = Math.max(housed, Math.min(d.total_arrivals, d.covered));
    return {
      homes: homes, places: places, housed: housed, other: covered - housed,
      waiting: d.total_arrivals - covered,
      schools: SCHOOL_PLOTS.slice(0, Math.min(SCHOOL_PLOTS.length, Math.ceil(d.services / 8))),
      depots: DEPOT_PLOTS.slice(0, Math.min(DEPOT_PLOTS.length, Math.ceil(d.infrastructure / 6))),
      community: COMMUNITY_PLOTS.slice(0, Math.min(COMMUNITY_PLOTS.length, Math.ceil(d.community / 8))),
    };
  }

  /** The dots for the last round's arrivals: how many people each stands for and where it goes. */
  function arrivalDots(d, town) {
    const arrived = Math.min(Math.round(d.last_arrivals), Math.round(d.total_arrivals));
    if (arrived <= 0) return { people: 0, list: [] };
    const each = Math.max(1, Math.ceil(arrived / MAX_DOTS));
    const list = [];
    for (let k = 0; k * each < arrived; k += 1) {
      const place = d.total_arrivals - arrived + Math.min(arrived, (k + 0.5) * each);
      const index = town.places && place <= town.housed
        ? Math.min(town.homes.length - 1, Math.floor(place / town.places)) : -1;
      const others = town.schools.concat(town.depots);
      const lodging = index < 0 && place <= town.housed + town.other && others.length ? others[k % others.length] : null;
      const home = index >= 0 ? town.homes[index] : lodging;
      // A little offset so several groups at one door stay countable; below a school or depot, not over its name.
      const nudge = ((k % 5) - 2) * 7;
      const door = home ? home.y + (index >= 0 ? 16 : 32) : 0;
      const path = home
        ? [[GATE_X, ROAD_Y], [home.street, ROAD_Y], [home.street, door], [home.x + nudge, door]]
        : [[GATE_X, ROAD_Y], [HALL.x, ROAD_Y], [HALL.x + nudge, HALL.y + 30 + Math.floor(k / 5) * 10]];
      list.push({ home: index, to: index >= 0 ? "home" : lodging ? "lodging" : "hall", path: path });
    }
    return { people: each, list: list };
  }

  function along(path, t) {
    let total = 0;
    const legs = [];
    for (let i = 1; i < path.length; i += 1) {
      const len = Math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]);
      legs.push(len);
      total += len;
    }
    let left = Math.max(0, Math.min(1, t)) * total;
    for (let i = 0; i < legs.length; i += 1) {
      if (left <= legs[i] && legs[i] > 0) {
        const f = left / legs[i];
        return [path[i][0] + (path[i + 1][0] - path[i][0]) * f, path[i][1] + (path[i + 1][1] - path[i][1]) * f];
      }
      left -= legs[i];
    }
    return path[path.length - 1].slice();
  }

  // ---- settings the picture follows ----------------------------------------------------------
  function motionOff() {
    const root = document.documentElement;
    return root.classList.contains("reduce-motion")
      || root.getAttribute("data-anim-speed") === "off"
      || root.getAttribute("data-lite") === "true"
      || !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  }
  function animScale() {
    const v = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--drift-anim-scale"));
    return v > 0 ? v : 1;
  }
  function lightChoice() {
    const v = ui.light.value;
    return v === "round" ? PHASES[(Math.max(1, shown().round) - 1) % PHASES.length] : PHASES[Number(v)] || PHASES[1];
  }

  function shown() { return past || data; }

  // ---- drawing -------------------------------------------------------------------------------
  function el(tag, attrs, parent) {
    const node = document.createElementNS(NS, tag);
    for (const k of Object.keys(attrs)) node.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(node);
    return node;
  }
  function road(parent, x1, y1, x2, y2, width) {
    el("line", { x1: x1, y1: y1, x2: x2, y2: y2, stroke: "#5b5a62", "stroke-width": width, "stroke-linecap": "round" }, parent);
    el("line", { x1: x1, y1: y1, x2: x2, y2: y2, stroke: "#d8d2b8", "stroke-width": 2, "stroke-dasharray": "10 14" }, parent);
  }
  function label(parent, x, y, text, size) {
    const t = el("text", { x: x, y: y, "text-anchor": "middle", "font-size": size || 15, "font-weight": "700", fill: "#1d1b22" }, parent);
    t.textContent = text;
  }
  function windows(parent, x, y, count, lit) {
    for (let i = 0; i < count; i += 1) {
      el("rect", { x: x + i * 18, y: y, width: 11, height: 11, fill: lit ? "#ffe27a" : "#4d5670", class: lit ? "townview-lit" : "" }, parent);
    }
  }

  function draw() {
    if (!ui || !data || ui.panel.hidden) return;
    const d = shown();
    const town = layout(d);
    const [name, sky, ground, wash, washAlpha, lit] = lightChoice();
    stopDots();
    const held = ui.svg.contains(document.activeElement) ? Number(document.activeElement.getAttribute("data-i")) : -1;
    ui.svg.textContent = "";
    buildings = [];
    const back = el("g", { "aria-hidden": "true" }, ui.svg);
    el("rect", { x: 0, y: 0, width: W, height: H, fill: ground, class: "townview-ground" }, back);
    el("rect", { x: 0, y: 0, width: W, height: 70, fill: sky, class: "townview-sky" }, back);
    el("ellipse", { cx: W / 2, cy: ROAD_Y, rx: W / 2 - 30, ry: H / 2 - 40, class: "townview-arkring" }, back); // Arkship mode only
    if (name === "Night") el("circle", { cx: 1120, cy: 35, r: 18, fill: "#f4f1d0" }, back);
    else el("circle", { cx: name === "Morning" ? 90 : name === "Midday" ? 600 : 1110, cy: 35, r: 20, fill: "#ffd35c" }, back);

    const used = town.homes.concat(town.schools, town.depots);
    const far = used.reduce((m, p) => Math.max(m, p.street), STREETS[0]);
    road(back, GATE_X, ROAD_Y, Math.min(W - 20, far + 100), ROAD_Y, 26);
    road(back, HALL.x, ROAD_Y, HALL.x, HALL.y + 30, 14);
    for (const street of STREETS) {
      const ys = used.filter((p) => p.street === street).map((p) => p.y);
      if (ys.length) road(back, street, Math.min(ROAD_Y, ...ys), street, Math.max(ROAD_Y, ...ys), 14);
    }
    el("rect", { x: 4, y: ROAD_Y - 34, width: 12, height: 68, fill: "#e8e4d4" }, back);
    label(back, 58, ROAD_Y + 34, "Arrivals", 14);

    const things = el("g", { "aria-hidden": "true" }, ui.svg);
    const glow = [];
    // reception hall: a long tent, a different shape from every home, with its head count
    el("path", { d: `M${HALL.x - 56} ${HALL.y + 22} L${HALL.x - 40} ${HALL.y - 22} L${HALL.x + 40} ${HALL.y - 22} L${HALL.x + 56} ${HALL.y + 22} Z`,
      fill: "#e7dcc0", stroke: "#1d1b22", "stroke-width": 2 }, things);
    label(things, HALL.x, HALL.y - 30, "Reception hall");
    label(things, HALL.x, HALL.y + 8, String(Math.round(town.waiting)), 18);
    buildings.push({ type: "hall", index: 0, people: town.waiting, name: "Reception hall", x: HALL.x, y: HALL.y,
      detail: `${Math.round(town.waiting)} people beyond the region's capacity` });

    town.homes.forEach((h, i) => {
      el("rect", { x: h.x - 30, y: h.y - 18, width: 60, height: 36, fill: "#f0c9a0", stroke: "#1d1b22", "stroke-width": 2, class: "townview-home" }, things);
      el("path", { d: `M${h.x - 36} ${h.y - 16} L${h.x} ${h.y - 44} L${h.x + 36} ${h.y - 16} Z`, fill: "#a4523f", stroke: "#1d1b22", "stroke-width": 2 }, things);
      el("rect", { x: h.x - 30, y: h.y + 22, width: 60, height: 6, fill: "#f6f3ea", stroke: "#1d1b22", "stroke-width": 1 }, things);
      el("rect", { x: h.x - 30, y: h.y + 22, width: 60 * (h.places ? h.people / h.places : 0), height: 6, fill: "#1d1b22" }, things);
      glow.push([h.x - 22, h.y - 8, 3, lit && h.people > 0]);
      buildings.push({ type: "home", index: i, people: h.people, places: town.places, name: `Home ${i + 1} of ${town.homes.length}`, x: h.x, y: h.y,
        detail: `${Math.round(h.people)} of ${Math.round(h.places)} places filled` });
    });
    town.schools.forEach((s, i) => {
      el("rect", { x: s.x - 40, y: s.y - 22, width: 80, height: 44, fill: "#b9d3ee", stroke: "#1d1b22", "stroke-width": 2 }, things);
      el("path", { d: `M${s.x} ${s.y - 22} L${s.x} ${s.y - 46} L${s.x + 18} ${s.y - 40} L${s.x} ${s.y - 34}`, fill: "#2c5f8a", stroke: "#1d1b22", "stroke-width": 2 }, things);
      label(things, s.x, s.y + 17, "School", 13);
      glow.push([s.x - 30, s.y - 14, 4, lit]);
      buildings.push({ type: "school", index: i, name: `Learning centre ${i + 1} of ${town.schools.length}`, x: s.x, y: s.y, detail: "Integration Services" });
    });
    town.depots.forEach((p, i) => {
      el("rect", { x: p.x - 36, y: p.y - 10, width: 48, height: 32, fill: "#c8c6cf", stroke: "#1d1b22", "stroke-width": 2 }, things);
      el("circle", { cx: p.x + 26, cy: p.y - 14, r: 16, fill: "#9fb6c4", stroke: "#1d1b22", "stroke-width": 2 }, things);
      el("line", { x1: p.x + 26, y1: p.y + 2, x2: p.x + 26, y2: p.y + 22, stroke: "#1d1b22", "stroke-width": 3 }, things);
      label(things, p.x - 12, p.y + 12, "Works", 13);
      buildings.push({ type: "depot", index: i, name: `Works depot ${i + 1} of ${town.depots.length}`, x: p.x, y: p.y, detail: "Infrastructure" });
    });
    town.community.forEach((c, i) => {
      el("path", { d: `M${c.x - 24} ${c.y + 14} A24 26 0 0 1 ${c.x + 24} ${c.y + 14} Z`, fill: "#d9c5ea", stroke: "#1d1b22", "stroke-width": 2 }, things);
      label(things, c.x, c.y + 10, "Hall", 12);
      buildings.push({ type: "community", index: i, name: `Community space ${i + 1} of ${town.community.length}`, x: c.x, y: c.y, detail: "Community space" });
    });

    el("rect", { x: 0, y: 0, width: W, height: H, fill: wash, opacity: washAlpha, "pointer-events": "none" }, ui.svg);
    const lights = el("g", { "aria-hidden": "true" }, ui.svg);
    for (const [x, y, count, on] of glow) windows(lights, x, y, count, on);
    const lamps = Math.min(24, town.depots.length * 3);   // Infrastructure lights the main road
    for (let i = 0; i < lamps; i += 1) {
      el("circle", { cx: 90 + i * 44, cy: ROAD_Y - 20, r: lit ? 6 : 3, fill: lit ? "#ffe27a" : "#2d2b33", class: "townview-lamp" }, lights);
    }
    if (selected >= buildings.length) selected = -1;
    if (selected >= 0) ring(lights, buildings[selected]);

    const arrivals = arrivalDots(d, town);
    const layer = el("g", { class: "townview-dots", "aria-hidden": "true" }, ui.svg);
    dots = arrivals.list.map((a, i) => {
      const end = a.path[a.path.length - 1];
      const node = el("circle", { r: 8, cx: end[0], cy: end[1], fill: "#ffffff", stroke: "#14121a", "stroke-width": 3 }, layer);
      return { node: node, path: a.path, start: i * STAGGER_MS };
    });
    // One clear, focusable target on top of each building, in reading order (hall, homes, centres, depots, halls).
    const hits = el("g", { class: "townview-hits" }, ui.svg);
    buildings.forEach((b, i) => {
      const [hw, hh] = HALF[b.type];
      el("rect", { x: b.x - hw, y: b.y - hh - 6, width: hw * 2, height: hh * 2 + 6, rx: 8, fill: "transparent",
        class: "townview-hit", "data-i": i, tabindex: "0", role: "button", "aria-label": `${b.name}: ${b.detail}` }, hits);
    });
    summarise(town, arrivals, name, d);
    if (held >= 0) focusBuilding(Math.min(held, buildings.length - 1));
    ui.panel.dispatchEvent(new CustomEvent("townview-drawn"));
  }

  function focusBuilding(i) {
    const node = ui.svg.querySelector(`.townview-hit[data-i="${i}"]`);
    if (node) node.focus({ preventScroll: true });
  }

  /** Pans (without zooming) until a building is inside the picture. */
  function reveal(b) {
    const h = view.w * H / W;
    if (b.x - 50 < view.x || b.x + 50 > view.x + view.w) view.x = b.x - view.w / 2;
    if (b.y - 50 < view.y || b.y + 50 > view.y + h) view.y = b.y - h / 2;
    applyView();
  }

  function ring(parent, b) {
    el("circle", { cx: b.x, cy: b.y, r: 54, fill: "none", stroke: "#14121a", "stroke-width": 7, class: "townview-ring" }, parent);
    el("circle", { cx: b.x, cy: b.y, r: 54, fill: "none", stroke: "#ffffff", "stroke-width": 3, "stroke-dasharray": "12 8" }, parent);
  }

  function plural(n, one, many) { return `${n} ${n === 1 ? one : many}`; }

  function summarise(town, arrivals, phase, d) {
    const moved = arrivals.list.length
      ? `${Math.round(d.last_arrivals)} people arrived last round (each dot is up to ${arrivals.people}).`
      : "No arrivals yet.";
    ui.summary.textContent = `${past ? "Looking back. " : ""}Round ${d.round}, ${phase.toLowerCase()} light. ${plural(town.homes.length, "home", "homes")} `
      + `house ${Math.round(town.housed)} of ${Math.round(d.housing)} places; ${Math.round(town.other)} more covered by other capacity; `
      + `${Math.round(town.waiting)} waiting at the reception hall. `
      + `${plural(town.schools.length, "learning centre", "learning centres")}, ${plural(town.depots.length, "works depot", "works depots")}. `
      + `Strain: ${d.strain}. ${moved}`;
    ui.replay.disabled = motionOff() || !arrivals.list.length;
    ui.replay.title = motionOff() ? "Motion is off (Reduce Motion, lite mode or Animation speed Off): the dots stand at their doors." : "";
  }

  // ---- the dots on the roads -----------------------------------------------------------------
  function place(dot, t) {
    const [x, y] = along(dot.path, t);
    dot.node.setAttribute("cx", x.toFixed(1));
    dot.node.setAttribute("cy", y.toFixed(1));
  }
  function stopDots() {
    if (frame) cancelAnimationFrame(frame);
    frame = 0;
    for (const dot of dots) place(dot, 1);
    if (ui) ui.stage.removeAttribute("data-moving");
  }
  function runDots() {
    stopDots();
    if (!dots.length || motionOff() || ui.panel.hidden) return;
    const travel = TRAVEL_MS * animScale();
    const stagger = animScale();
    let begun = null;
    for (const dot of dots) place(dot, 0);
    ui.stage.setAttribute("data-moving", "true");
    frame = requestAnimationFrame(function tick(now) {
      if (begun === null) begun = now;
      if (ui.panel.hidden || motionOff()) { stopDots(); return; }
      let going = false;
      for (const dot of dots) {
        const t = Math.max(0, now - begun - dot.start * stagger) / travel;
        place(dot, t);
        if (t < 1) going = true;
      }
      if (going) frame = requestAnimationFrame(tick);
      else { frame = 0; ui.stage.removeAttribute("data-moving"); }
    });
  }

  // ---- pan and zoom --------------------------------------------------------------------------
  function applyView() {
    view.w = Math.max(MIN_VIEW, Math.min(W, view.w));
    const h = view.w * H / W;
    view.x = Math.max(0, Math.min(W - view.w, view.x));
    view.y = Math.max(0, Math.min(H - h, view.y));
    ui.svg.setAttribute("viewBox", `${view.x.toFixed(1)} ${view.y.toFixed(1)} ${view.w.toFixed(1)} ${h.toFixed(1)}`);
    ui.zoomIn.disabled = view.w <= MIN_VIEW;
    ui.zoomOut.disabled = view.w >= W;
  }
  function zoom(factor, cx, cy) {
    const h = view.w * H / W;
    const px = cx === undefined ? view.x + view.w / 2 : cx;
    const py = cy === undefined ? view.y + h / 2 : cy;
    const next = Math.max(MIN_VIEW, Math.min(W, view.w * factor));
    const k = next / view.w;
    view = { x: px - (px - view.x) * k, y: py - (py - view.y) * k, w: next };
    applyView();
  }
  function pan(dx, dy) { view.x += dx; view.y += dy; applyView(); }
  function reset() { view = { x: 0, y: 0, w: W }; applyView(); }

  function step(direction) {
    if (!buildings.length) return;
    select(selected < 0 ? (direction > 0 ? 0 : buildings.length - 1) : (selected + direction + buildings.length) % buildings.length);
  }

  function select(index) {
    selected = index;
    draw();
    const b = buildings[selected];
    view.w = Math.min(view.w, 600);
    view.x = b.x - view.w / 2;
    view.y = b.y - view.w * H / W / 2;
    applyView();
    ui.live.textContent = `${b.name}: ${b.detail}.`;
  }

  function worldPoint(event) {
    const m = ui.svg.getScreenCTM();
    if (!m) return [undefined, undefined];
    const p = new DOMPoint(event.clientX, event.clientY).matrixTransform(m.inverse());
    return [p.x, p.y];
  }

  function onKey(event) {
    if (event.ctrlKey || event.metaKey || event.altKey) return;
    const move = view.w / 8;
    const actions = {
      ArrowLeft: () => pan(-move, 0), ArrowRight: () => pan(move, 0), ArrowUp: () => pan(0, -move), ArrowDown: () => pan(0, move),
      "+": () => zoom(0.8), "=": () => zoom(0.8), "-": () => zoom(1.25), _: () => zoom(1.25), 0: reset, Home: reset,
      "]": () => step(1), "[": () => step(-1),
    };
    if (!Object.prototype.hasOwnProperty.call(actions, event.key)) return;
    event.preventDefault();
    event.stopPropagation();
    actions[event.key]();
  }

  // ---- the window ----------------------------------------------------------------------------
  function button(parent, id, text, name, onClick) {
    const b = document.createElement("button");
    b.type = "button";
    b.id = id;
    b.className = "secondary";
    b.textContent = text;
    if (name) b.setAttribute("aria-label", name);
    b.addEventListener("click", onClick);
    parent.appendChild(b);
    return b;
  }

  function lightPicker(bar) {
    const lightLabel = document.createElement("label");
    lightLabel.textContent = "Light ";
    const select = document.createElement("select");
    select.id = "townview-light";
    [["round", "Follows the round"]].concat(PHASES.map((p, i) => [String(i), p[0]])).forEach(([value, text]) => {
      const o = document.createElement("option");
      o.value = value;
      o.textContent = text;
      select.appendChild(o);
    });
    try { select.value = localStorage.getItem(LIGHT_KEY) || "round"; } catch (e) { /* storage blocked */ }
    if (select.selectedIndex < 0) select.value = "round";
    select.addEventListener("change", () => {
      try { localStorage.setItem(LIGHT_KEY, select.value); } catch (e) { /* convenience only */ }
      draw();
    });
    lightLabel.appendChild(select);
    bar.appendChild(lightLabel);
    return select;
  }

  function dragToPan(stage) {
    let drag = null, dragged = false;
    stage.addEventListener("pointerdown", (event) => {
      if (event.button !== 0) return;
      dragged = false;
      drag = { id: event.pointerId, x: event.clientX, y: event.clientY, sx: event.clientX, sy: event.clientY };
    });
    stage.addEventListener("pointermove", (event) => {
      if (!drag || event.pointerId !== drag.id) return;
      if (!dragged) { // a small wobble is still a click on a building; only a real drag moves the map
        if (Math.hypot(event.clientX - drag.sx, event.clientY - drag.sy) < 5) return;
        dragged = true;
        try { stage.setPointerCapture(event.pointerId); } catch (e) { /* synthetic events */ }
      }
      const m = ui.svg.getScreenCTM();
      const scale = m && m.a ? m.a : 1;
      pan((drag.x - event.clientX) / scale, (drag.y - event.clientY) / scale);
      drag.x = event.clientX;
      drag.y = event.clientY;
    });
    const end = () => { drag = null; };
    stage.addEventListener("pointerup", end);
    stage.addEventListener("pointercancel", end);
    stage.addEventListener("click", (event) => {
      if (dragged) { dragged = false; event.stopPropagation(); }
    }, true);
    stage.addEventListener("wheel", (event) => {
      event.preventDefault();
      const [x, y] = worldPoint(event);
      zoom(event.deltaY < 0 ? 0.88 : 1 / 0.88, x, y);
    }, { passive: false });
  }

  function paragraph(id, className, text) {
    const p = document.createElement("p");
    if (id) p.id = id;
    if (className) p.className = className;
    p.textContent = text || "";
    return p;
  }

  function build() {
    const panel = document.getElementById("townview-panel");
    const body = document.getElementById("townview-body");
    const toggle = document.getElementById("townview-toggle-button");
    if (!panel || !body || !toggle) return;
    const bar = document.createElement("div");
    bar.className = "townview-controls";
    const stage = document.createElement("div");
    stage.className = "townview-stage";
    stage.tabIndex = 0;
    stage.setAttribute("role", "group");
    stage.setAttribute("aria-label", "Town map. Arrow keys pan, plus and minus zoom, 0 shows the whole town. Tab or square brackets step through the buildings; Enter opens one.");
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, focusable: "false" }, stage);
    const summary = paragraph("townview-summary");
    const live = paragraph("townview-building");
    live.setAttribute("role", "status");
    const note = paragraph("", "panel-note", "A picture of your region, not a separate rule. Drag to move, scroll to zoom, click a building to open it, right-click for actions, hold Shift over one to compare with the neighbour, Ctrl+F to find. The bar under each home shows how full it is.");

    ui = { panel: panel, stage: stage, svg: svg, summary: summary, live: live };
    ui.zoomIn = button(bar, "townview-zoom-in", "＋", "Zoom in", () => zoom(0.8));
    ui.zoomOut = button(bar, "townview-zoom-out", "－", "Zoom out", () => zoom(1.25));
    button(bar, "townview-reset", "Whole town", "", reset);
    button(bar, "townview-prev", "◀ Building", "Previous building", () => step(-1));
    button(bar, "townview-next", "Building ▶", "Next building", () => step(1));
    ui.replay = button(bar, "townview-replay", "↻ Replay arrivals", "", runDots);
    ui.light = lightPicker(bar);
    body.append(bar, stage, summary, live, note);
    stage.addEventListener("keydown", onKey);
    dragToPan(stage);
    svg.addEventListener("focusin", (event) => {
      const b = buildings[Number(event.target.getAttribute("data-i"))];
      if (!b) return;
      reveal(b);
      live.textContent = `${b.name}: ${b.detail}.`;
    });
    window.DriftTownView.api = {
      ui: ui, bar: bar, stage: stage, svg: svg, draw: draw, select: select, focus: focusBuilding, zoom: zoom,
      mark: (i) => { selected = i; draw(); reveal(buildings[i]); },
      buildings: () => buildings, shown: shown, isPast: () => !!past,
      showPast: (frame) => { past = frame; if (!panel.hidden) draw(); },
      layoutOf: layout,
    };
    document.dispatchEvent(new CustomEvent("townview-ready"));

    toggle.hidden = false;
    toggle.setAttribute("aria-expanded", "false");
    toggle.addEventListener("click", () => { panel.hidden = !panel.hidden; });
    new MutationObserver(() => {
      toggle.setAttribute("aria-expanded", panel.hidden ? "false" : "true");
      if (panel.hidden) { stopDots(); return; }
      refresh();
      applyView();
      draw();
      runDots();
    }).observe(panel, { attributes: true, attributeFilter: ["hidden"] });
    new MutationObserver(() => {
      if (!motionOff()) return;
      stopDots();
      draw();
    }).observe(document.documentElement, { attributes: true, attributeFilter: ["class", "data-lite", "data-anim-speed"] });
    document.addEventListener("keydown", (event) => {
      if (event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey || event.repeat) return;
      if (event.key !== "t" && event.key !== "T") return;
      const t = event.target;
      if (t && t.closest && t.closest("input, textarea, select, [contenteditable=true]")) return;
      event.preventDefault();
      toggle.click();
    });
  }

  function refresh() {
    try {
      const fn = window.pyodide && window.pyodide.globals.get("townview_data");
      if (!fn) return;
      data = JSON.parse(fn());
      if (fn.destroy) fn.destroy();
    } catch (e) { /* the view is only a picture */ }
  }

  /** drift_visuals.push_townview() calls this after every redraw of the game. */
  window.driftTownView = function (json) {
    const next = JSON.parse(json);
    if (data && next.round !== data.round) past = null;
    document.dispatchEvent(new CustomEvent("drift-redraw"));
    const same = data && JSON.stringify(data) === JSON.stringify(next);
    const advanced = data && next.round === data.round + 1;
    data = next;
    if (same || !ui || ui.panel.hidden) return;
    draw();
    if (advanced) runDots();
  };
  window.DriftTownView = { layout: layout, arrivalDots: arrivalDots, along: along };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", build);
  else build();
})();
