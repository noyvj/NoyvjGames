// Page-side helpers for the harbour panels (the panels themselves are drawn by the tide_*.py modules).
(function () {
  "use strict";

  // R4-PI-3: read the newest Wikipedia summary for a specimen jar, only when asked.
  document.addEventListener("click", async (event) => {
    const button = event.target.closest && event.target.closest("[data-wiki]");
    if (!button) return;
    const out = document.getElementById("jar-live");
    if (!out) return;
    const title = button.getAttribute("data-wiki");
    out.textContent = "Reading Wikipedia...";
    try {
      const response = await fetch("https://en.wikipedia.org/api/rest_v1/page/summary/" + encodeURIComponent(title.replace(/ /g, "_")));
      if (!response.ok) throw new Error(String(response.status));
      const body = await response.json();
      out.textContent = "Latest from Wikipedia (CC BY-SA), read just now: " + body.extract;
    } catch (error) {
      out.textContent = "Could not reach Wikipedia just now; the dated text above still applies.";
    }
  });
})();

// R4-PI-8: read one friend's save by the code they gave you (read only), then hand it to the game.
(function () {
  "use strict";
  const API_BASE = "https://noyvjgames.fastapicloud.dev";

  async function load() {
    const input = document.getElementById("friend-code");
    const status = document.getElementById("friend-status");
    const python = window.pyodide && window.pyodide.globals;
    if (!input || !status || !python) return;
    const code = input.value.trim();
    if (!/^[A-Za-z0-9_-]{4,60}$/.test(code)) { status.textContent = "Type the save code your friend gave you."; return; }
    status.textContent = "Looking for that harbour...";
    try {
      const response = await fetch(API_BASE + "/saves/" + encodeURIComponent(code), { cache: "no-store" });
      if (!response.ok) { status.textContent = response.status === 404 ? "No save has that code." : "The server is busy. Try again shortly."; return; }
      const body = await response.json();
      if (body.game_id !== "tide") { status.textContent = "That code is for a different game."; return; }
      const state = python.get("runstate").state;
      const sentence = python.get("set_friend")(state, JSON.stringify(body.save_data));
      python.get("render")();
      const after = document.getElementById("friend-status");
      if (after) after.textContent = sentence;
    } catch (error) {
      status.textContent = "Could not reach the server.";
    }
  }

  document.addEventListener("click", (event) => {
    if (event.target.closest && event.target.closest("[data-friend-load]")) load();
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && event.target.id === "friend-code") { event.preventDefault(); load(); }
  });
})();

// R4-PI-29: draw the low-poly coast from the numbers Python wrote on the canvas. Turning it only moves the view.
(function () {
  "use strict";
  const host = document.getElementById("tide-harbour");
  if (!host) return;
  const view = { yaw: 0.45, water: null, frame: 0 };
  const BASE = 8;

  const still = () => document.documentElement.getAttribute("data-reduced-motion") === "true" ||
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function poly(g, points, fill) {
    g.beginPath();
    points.forEach((p, i) => (i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])));
    g.closePath();
    g.fillStyle = fill;
    g.fill();
  }

  const shade = (rgb, light, alpha) => "rgba(" + rgb.map((v) => Math.min(255, Math.round(v * light))).join(",") + "," + (alpha === undefined ? 1 : alpha) + ")";

  function draw(canvas) {
    const data = JSON.parse(canvas.getAttribute("data-coast3d"));
    const g = canvas.getContext("2d");
    if (!g) return;
    const cols = data.cols;
    const total = data.rows.length + 2;
    const size = 48, lift = 1.25;
    const cos = Math.cos(view.yaw), sin = Math.sin(view.yaw);
    const at = (x, z, h) => [300 + (x * cos - z * sin) * size, 250 + (x * sin + z * cos) * size * 0.55 - h * lift];
    const water = BASE + view.water;
    const cells = [];
    for (let r = 0; r < total; r++) {
      for (let c = 0; c < cols; c++) {
        const x = c - cols / 2 + 0.5, z = r - total / 2 + 0.5;
        cells.push({ r, c, x, z, depth: x * sin + z * cos });
      }
    }
    cells.sort((a, b) => a.depth - b.depth);
    g.clearRect(0, 0, canvas.width, canvas.height);

    // Side faces that can be seen from here, as [corner, corner, normal].
    const sides = [[[0.5, -0.5], [0.5, 0.5], [1, 0]], [[-0.5, 0.5], [-0.5, -0.5], [-1, 0]],
      [[0.5, 0.5], [-0.5, 0.5], [0, 1]], [[-0.5, -0.5], [0.5, -0.5], [0, -1]]]
      .filter((s) => s[2][0] * sin + s[2][1] * cos > 0.01);
    const corners = [[-0.5, -0.5], [0.5, -0.5], [0.5, 0.5], [-0.5, 0.5]];

    function prism(cell, low, high, rgb, alpha, which) {
      which.forEach(([a, b, n]) => {
        const light = 0.72 + 0.14 * (n[0] * cos - n[1] * sin);
        poly(g, [at(cell.x + a[0], cell.z + a[1], low), at(cell.x + b[0], cell.z + b[1], low),
          at(cell.x + b[0], cell.z + b[1], high), at(cell.x + a[0], cell.z + a[1], high)], shade(rgb, light, alpha));
      });
      const top = corners.map((k) => at(cell.x + k[0], cell.z + k[1], high));
      const odd = (cell.r * 3 + cell.c) % 2;
      poly(g, [top[0], top[1], top[2]], shade(rgb, odd ? 1.06 : 0.97, alpha));
      poly(g, [top[0], top[2], top[3]], shade(rgb, odd ? 0.95 : 1.03, alpha));
    }

    cells.forEach((cell) => {
      const row = data.rows[cell.r];
      let height = 2;
      if (row) {
        height = BASE + row.h;
        if (row.kind === "sand") height = Math.max(height, water + 3);
        const colour = row.kind === "sand" ? [224, 201, 138] : row.kind === "retreat" ? [138, 128, 112] : row.wall ? [150, 156, 164] : [116, 170, 92];
        prism(cell, 0, height, colour, 1, sides);
        const dry = height > water;
        if (row.kind === "land" && dry && (cell.r * 5 + cell.c * 3) % 7 === 0) {
          const small = { x: cell.x, z: cell.z, r: cell.r, c: cell.c };
          [[0.22, height, height + 9, [232, 214, 190]], [0.28, height + 9, height + 13, [190, 82, 66]]].forEach(([half, lo, hi, rgb]) => {
            sides.forEach(([a, b, n]) => poly(g, [at(small.x + a[0] * half * 2, small.z + a[1] * half * 2, lo), at(small.x + b[0] * half * 2, small.z + b[1] * half * 2, lo),
              at(small.x + b[0] * half * 2, small.z + b[1] * half * 2, hi), at(small.x + a[0] * half * 2, small.z + a[1] * half * 2, hi)], shade(rgb, 0.8 + 0.14 * (n[0] * cos - n[1] * sin))));
            poly(g, corners.map((k) => at(small.x + k[0] * half * 2, small.z + k[1] * half * 2, hi)), shade(rgb, 1.08));
          });
        }
        if (cell.c === cols - 1 && data.sites.indexOf(cell.r) !== -1) {
          const foot = at(cell.x, cell.z, height);
          poly(g, [[foot[0] - 6, foot[1]], [foot[0] + 6, foot[1]], [foot[0] + 3, foot[1] - 30], [foot[0] - 3, foot[1] - 30]], "#f4f1e8");
          poly(g, [[foot[0] - 5, foot[1] - 30], [foot[0] + 5, foot[1] - 30], [foot[0], foot[1] - 39]], "#d2493c");
        }
      } else {
        prism(cell, 0, height, [196, 170, 120], 1, sides);
      }
      if (water > height) {
        const outer = sides.filter(([, , n]) => (n[0] === 1 && cell.c === cols - 1) || (n[0] === -1 && cell.c === 0) ||
          (n[1] === 1 && cell.r === total - 1) || (n[1] === -1 && cell.r === 0));
        prism(cell, height, water, [42, 127, 174], 0.72, outer);
      }
    });
  }

  function show(rise) {
    const canvas = host.querySelector("canvas[data-coast3d]");
    if (!canvas) return;
    const target = JSON.parse(canvas.getAttribute("data-coast3d")).sea;
    if (view.water === null || still()) view.water = target;
    if (rise && !still()) view.water = 0;
    cancelAnimationFrame(view.frame);
    const step = () => {
      const gap = target - view.water;
      view.water = Math.abs(gap) < 0.3 ? target : view.water + gap * 0.04;
      draw(canvas);
      if (view.water !== target) view.frame = requestAnimationFrame(step);
    };
    step();
  }

  function turn(by) {
    view.yaw += by;
    const canvas = host.querySelector("canvas[data-coast3d]");
    if (canvas) draw(canvas);
  }

  host.addEventListener("click", (event) => {
    const button = event.target.closest && event.target.closest("[data-coast3d-turn]");
    if (!button) return;
    const which = button.getAttribute("data-coast3d-turn");
    if (which === "rise") show(true);
    else turn(which === "left" ? -Math.PI / 8 : Math.PI / 8);
  });
  host.addEventListener("keydown", (event) => {
    if (!event.target.matches("canvas[data-coast3d]") || (event.key !== "ArrowLeft" && event.key !== "ArrowRight")) return;
    event.preventDefault();
    turn(event.key === "ArrowLeft" ? -Math.PI / 16 : Math.PI / 16);
  });
  let dragX = null;
  host.addEventListener("pointerdown", (event) => {
    if (!event.target.matches("canvas[data-coast3d]")) return;
    dragX = event.clientX;
    event.target.setPointerCapture(event.pointerId);
  });
  host.addEventListener("pointermove", (event) => {
    if (dragX === null) return;
    turn((event.clientX - dragX) * 0.01);
    dragX = event.clientX;
  });
  ["pointerup", "pointercancel"].forEach((type) => host.addEventListener(type, () => { dragX = null; }));

  new MutationObserver(() => show(false)).observe(host, { childList: true, subtree: true });
  show(false);
})();
