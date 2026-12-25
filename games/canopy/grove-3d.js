/* R4-PC-14: a low-poly 3D view of the forest that you can turn, drawn on a plain canvas (flat shaded faces, far ones
   first). Dragging only turns the view; a tap selects a plot, just as in the flat grid. */
(function () {
  "use strict";
  const grove = window.CanopyGrove;
  if (!grove) return;
  const view = { turn: 0.6, tilt: 0.62 };
  let data = null;
  let ground = [];
  let canvas = null;
  const LEAF = { standard: [63, 125, 69], pine: [42, 100, 72], oak: [104, 128, 46], orchard: [96, 150, 80], meadow: [150, 170, 70] };
  const SOIL = { preserved: [86, 120, 62], recovered: [100, 128, 68], replanting: [132, 104, 66], cleared: [138, 107, 69] };
  const shade = (colour, light) => "rgb(" + colour.map((c) => Math.round(Math.max(0, Math.min(255, c * light)))).join(",") + ")";

  function project(x, y, z) {
    const s = Math.sin(view.turn), c = Math.cos(view.turn);
    const rx = x * c - z * s, rz = x * s + z * c;
    return [rx, rz * Math.sin(view.tilt) - y * Math.cos(view.tilt), rz];
  }

  /* A face is a list of 3D points with a colour; its depth is the average distance from the viewer. */
  function face(points, colour, light) {
    const flat = points.map((p) => project(...p));
    return { flat, fill: shade(colour, light), depth: flat.reduce((sum, p) => sum + p[2], 0) / flat.length };
  }

  /* A cone of five faces: the low-poly tree crown. */
  function cone(faces, x, z, base, radius, height, colour) {
    for (let i = 0; i < 5; i += 1) {
      const a = i * Math.PI * 0.4, b = (i + 1) * Math.PI * 0.4;
      const light = 0.75 + 0.45 * Math.max(0, Math.cos((a + b) / 2 + view.turn - 0.9));
      faces.push(face([[x + radius * Math.cos(a), base, z + radius * Math.sin(a)], [x + radius * Math.cos(b), base, z + radius * Math.sin(b)], [x, base + height, z]], colour, light));
    }
  }

  function draw() {
    if (!canvas || !canvas.isConnected || !data) return;
    const g = canvas.getContext("2d");
    const w = canvas.width, h = canvas.height;
    const span = Math.hypot(data.cols, data.rows);
    const scale = Math.min(w / (span + 0.6), h / (span * Math.sin(view.tilt) + 1.8));
    g.clearRect(0, 0, w, h);
    const put = (p) => [w / 2 + p[0] * scale, h / 2 + 0.4 * scale + p[1] * scale];
    const poly = (points, fill, stroke) => {
      g.beginPath();
      points.forEach((p, i) => (i ? g.lineTo(...put(p)) : g.moveTo(...put(p))));
      g.closePath();
      g.fillStyle = fill;
      g.fill();
      if (stroke) { g.strokeStyle = stroke; g.lineWidth = 3; g.stroke(); }
    };
    ground = [];
    const trees = [];
    data.plots.map((plot) => {
      const x = (plot.index % data.cols) - (data.cols - 1) / 2, z = Math.floor(plot.index / data.cols) - (data.rows - 1) / 2;
      return { plot, x, z, depth: project(x, 0, z)[2] };
    }).sort((a, b) => a.depth - b.depth).forEach(({ plot, x, z }) => {
      const corners = [[x - 0.48, 0, z - 0.48], [x + 0.48, 0, z - 0.48], [x + 0.48, 0, z + 0.48], [x - 0.48, 0, z + 0.48]];
      const tile = face(corners, SOIL[plot.state], 1);
      ground.push({ index: plot.index, points: tile.flat.map(put) });
      const faces = [];
      if (plot.state === "cleared") {
        faces.push(face([[x - 0.1, 0, z], [x + 0.1, 0, z], [x + 0.1, 0.14, z], [x - 0.1, 0.14, z]], [120, 86, 52], 1));
      } else {
        const size = plot.state === "replanting" ? 0.35 : 0.6 + 0.4 * plot.grown;
        faces.push(face([[x - 0.06, 0, z], [x + 0.06, 0, z], [x + 0.05, 0.3 * size, z], [x - 0.05, 0.3 * size, z]], [107, 74, 44], 1));
        const leaf = LEAF[plot.species] || LEAF.standard;
        if (plot.species === "meadow") cone(faces, x, z, 0.02, 0.4, 0.18, leaf);
        else if (plot.species === "pine") { cone(faces, x, z, 0.2 * size, 0.34 * size, 0.6 * size, leaf); cone(faces, x, z, 0.55 * size, 0.24 * size, 0.55 * size, leaf); }
        else cone(faces, x, z, 0.25 * size, 0.42 * size, 0.8 * size, leaf);
        if (plot.wild) faces.push(face([[x + 0.3, 0.05, z + 0.3], [x + 0.4, 0.05, z + 0.3], [x + 0.35, 0.18, z + 0.3]], [255, 209, 102], 1));
      }
      poly(tile.flat, tile.fill, plot.index === data.selected ? "#fff" : null);
      trees.push({ faces, depth: project(x, 0, z)[2] });
    });
    trees.forEach((tree) => tree.faces.sort((a, b) => a.depth - b.depth).forEach((f) => poly(f.flat, f.fill)));
  }

  function inside(point, polygon) {
    let hit = false;
    for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
      const [xi, yi] = polygon[i], [xj, yj] = polygon[j];
      if ((yi > point[1]) !== (yj > point[1]) && point[0] < (xj - xi) * (point[1] - yi) / (yj - yi) + xi) hit = !hit;
    }
    return hit;
  }

  function turn(dTurn, dTilt) {
    view.turn += dTurn;
    view.tilt = Math.max(0.3, Math.min(1.3, view.tilt + dTilt));
    if (canvas) canvas.dataset.turn = view.turn.toFixed(2);
    draw();
  }

  function refreshData() {
    data = grove.json("view3d_json");
    draw();
  }

  function build() {
    canvas = grove.el("canvas", { width: 640, height: 440, class: "forest-3d", tabindex: "0", role: "img",
      "aria-label": "Three-dimensional view of the forest. Arrow keys turn and tilt it. The flat grid holds the same plots." });
    let start = null;
    canvas.addEventListener("pointerdown", (e) => { start = { x: e.clientX, y: e.clientY, moved: false }; });
    canvas.addEventListener("pointermove", (e) => {
      if (!start || !e.buttons) return;
      const dx = e.clientX - start.x, dy = e.clientY - start.y;
      if (!start.moved && Math.hypot(dx, dy) < 6) return;
      start = { x: e.clientX, y: e.clientY, moved: true };
      turn(dx * 0.012, e.pointerType === "mouse" ? dy * 0.006 : 0);
    });
    canvas.addEventListener("pointerup", (e) => {
      if (start && !start.moved) {
        const box = canvas.getBoundingClientRect();
        const point = [(e.clientX - box.left) / box.width * canvas.width, (e.clientY - box.top) / box.height * canvas.height];
        const hit = [...ground].reverse().find((tile) => inside(point, tile.points));
        if (hit) { grove.call("select_plot", hit.index); refreshData(); }
      }
      start = null;
    });
    canvas.addEventListener("keydown", (e) => {
      const step = { ArrowLeft: [-0.2, 0], ArrowRight: [0.2, 0], ArrowUp: [0, 0.1], ArrowDown: [0, -0.1] }[e.key];
      if (!step) return;
      e.preventDefault();
      e.stopPropagation();
      turn(...step);
    });
    return canvas;
  }

  grove.register({
    id: "view3d", order: 12, icon: "\uD83C\uDFD4\uFE0F", title: "3D view",
    render(body) {
      body.append(grove.el("p", { text: "Drag to turn the forest, or use the arrows. Tap a plot to select it, then act on it as usual." }), build(),
        grove.el("div", { class: "grove-row" },
          grove.button("\u21BA Turn left", () => turn(-0.3, 0), { id: "v3-left" }), grove.button("\u21BB Turn right", () => turn(0.3, 0), { id: "v3-right" }),
          grove.button("Look from above", () => turn(0, 0.15), { id: "v3-up" }), grove.button("Look from lower", () => turn(0, -0.15), { id: "v3-down" })));
      refreshData();
    },
  });
  grove.everySecond(() => { if (grove.isOpen("view3d")) refreshData(); });
})();
