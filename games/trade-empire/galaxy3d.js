/* R4-PE-6: an optional low-poly view of the colonies and lanes, drawn on a 2D canvas with a tiny projection of its own
   (no library). It only reads te_do("galaxy"); nothing here sends, spends or changes a ship. It turns by itself only when
   motion is allowed, and can always be turned with a drag, the arrow keys or the buttons. */
(function () {
  "use strict";

  var panel = document.getElementById("galaxy-panel");
  var toggle = document.getElementById("galaxy-toggle-button");
  var canvas = document.getElementById("galaxy-canvas");
  if (!panel || !toggle || !canvas) return;

  var ctx = null, data = null, frame = 0, last = 0, fetched = 0;
  var yaw = 0.5, pitch = 0.6, zoom = 1, turning = true, drag = null, dirty = true;
  var meshes = {};
  var PALETTE = { "Home system": [108, 132, 190], "Kepler Cluster": [84, 158, 160], "Rift Colonies": [140, 108, 180], "Umbral Deep": [160, 92, 104] };

  function calm() {
    var c = document.documentElement.classList;
    var reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    return reduced || c.contains("reduce-motion") || c.contains("effects-off") || c.contains("battery-saver") ||
      !!(window.NoyvjLite && window.NoyvjLite.on && window.NoyvjLite.on());
  }

  function seeded(text) {
    var h = 2166136261;
    for (var i = 0; i < text.length; i++) { h ^= text.charCodeAt(i); h = Math.imul(h, 16777619); }
    return function () { h ^= h << 13; h ^= h >>> 17; h ^= h << 5; return (h >>> 0) / 4294967296; };
  }

  /* A jittered icosahedron: twelve points, twenty flat faces, the same shape for a colony every time. */
  var T = (1 + Math.sqrt(5)) / 2;
  var POINTS = [[-1, T, 0], [1, T, 0], [-1, -T, 0], [1, -T, 0], [0, -1, T], [0, 1, T], [0, -1, -T], [0, 1, -T], [T, 0, -1], [T, 0, 1], [-T, 0, -1], [-T, 0, 1]];
  var FACES = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]];
  function mesh(id) {
    if (!meshes[id]) {
      var rnd = seeded(id);
      meshes[id] = {
        lift: (rnd() - 0.5) * 0.7,
        points: POINTS.map(function (p) {
          var len = Math.hypot(p[0], p[1], p[2]), r = (0.75 + rnd() * 0.45) / len;
          return [p[0] * r, p[1] * r, p[2] * r];
        })
      };
    }
    return meshes[id];
  }

  var centre = { x: 310, y: 225 }, extent = 4;

  /* Centre on the colonies in reach, so a young corporation is not drawn in one corner. */
  function frameColonies() {
    var xs = data.colonies.map(function (c) { return c.x; }), ys = data.colonies.map(function (c) { return c.y; });
    centre = { x: (Math.min.apply(null, xs) + Math.max.apply(null, xs)) / 2, y: (Math.min.apply(null, ys) + Math.max.apply(null, ys)) / 2 };
    extent = Math.max(Math.max.apply(null, xs) - Math.min.apply(null, xs), Math.max.apply(null, ys) - Math.min.apply(null, ys)) / 110;
  }

  function place(colony) { return [(colony.x - centre.x) / 110, mesh(colony.id).lift, (colony.y - centre.y) / 110]; }

  function rotate(p) {
    var cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
    var x = p[0] * cy - p[2] * sy, z = p[0] * sy + p[2] * cy;
    return [x, p[1] * cp - z * sp, p[1] * sp + z * cp];
  }

  function project(v, size) {
    var k = 5.2 / (5.2 - v[2]);
    var scale = Math.min(size.w, size.h * 1.3) / (extent + 2) * zoom;
    return [size.w / 2 + v[0] * k * scale, size.h / 2 - v[1] * k * scale, k];
  }

  function shade(rgb, light, depth) {
    var fog = Math.max(0.35, Math.min(1, 0.78 + depth * 0.14));
    return "rgb(" + rgb.map(function (c) { return Math.round(c * light * fog + 6 * (1 - fog)); }).join(",") + ")";
  }

  function solid(at, shape, radius, rgb, size) {
    var world = shape.points.map(function (p) { return rotate([at[0] + p[0] * radius, at[1] + p[1] * radius, at[2] + p[2] * radius]); });
    var flat = world.map(function (v) { return project(v, size); });
    FACES.map(function (f) { return { f: f, z: world[f[0]][2] + world[f[1]][2] + world[f[2]][2] }; })
      .sort(function (a, b) { return a.z - b.z; })
      .forEach(function (entry) {
        var a = flat[entry.f[0]], b = flat[entry.f[1]], c = flat[entry.f[2]];
        if ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) >= 0) return; // the far side
        var u = world[entry.f[0]], v = world[entry.f[1]], w = world[entry.f[2]];
        var e1 = [v[0] - u[0], v[1] - u[1], v[2] - u[2]], e2 = [w[0] - u[0], w[1] - u[1], w[2] - u[2]];
        var n = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]];
        var len = Math.hypot(n[0], n[1], n[2]) || 1;
        var light = 0.3 + 0.75 * Math.max(0, (-0.5 * n[0] + 0.7 * n[1] + 0.5 * n[2]) / len);
        ctx.beginPath();
        ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.lineTo(c[0], c[1]); ctx.closePath();
        ctx.fillStyle = shade(rgb, light, entry.z / 3);
        ctx.fill();
      });
  }

  function measure() {
    var w = Math.max(240, Math.min(820, (canvas.parentNode && canvas.parentNode.clientWidth) || 620));
    var h = Math.round(Math.min(w * 0.72, 480));
    var ratio = Math.min(2, window.devicePixelRatio || 1);
    if (canvas.width !== Math.round(w * ratio) || canvas.height !== Math.round(h * ratio)) {
      canvas.width = Math.round(w * ratio);
      canvas.height = Math.round(h * ratio);
      canvas.style.width = w + "px";
      canvas.style.height = h + "px";
    }
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    return { w: w, h: h };
  }

  function draw() {
    if (!ctx) ctx = canvas.getContext("2d");
    if (!ctx || !data) return;
    frameColonies();
    var size = measure();
    ctx.fillStyle = "#04050c";
    ctx.fillRect(0, 0, size.w, size.h);
    var rnd = seeded("stars");
    ctx.fillStyle = "rgba(180, 190, 230, 0.35)";
    for (var i = 0; i < 70; i++) ctx.fillRect(Math.round(rnd() * size.w), Math.round(rnd() * size.h), 1, 1);
    var where = {};
    data.colonies.forEach(function (c) { where[c.id] = place(c); });
    ctx.lineWidth = 1;
    ctx.strokeStyle = "rgba(100, 118, 180, 0.45)";
    data.lanes.forEach(function (lane) {
      var a = project(rotate(where[lane[0]]), size), b = project(rotate(where[lane[1]]), size);
      ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke();
    });
    var things = data.colonies.map(function (c) { return { at: where[c.id], colony: c }; });
    data.ships.forEach(function (s) {
      var a = where[s.from], b = where[s.to];
      if (a && b) things.push({ at: [a[0] + (b[0] - a[0]) * s.t, a[1] + (b[1] - a[1]) * s.t, a[2] + (b[2] - a[2]) * s.t], ship: s });
    });
    things.map(function (t) { return { t: t, z: rotate(t.at)[2] }; })
      .sort(function (a, b) { return a.z - b.z; })
      .forEach(function (entry) {
        var t = entry.t, spot = project(rotate(t.at), size);
        if (t.ship) {
          ctx.fillStyle = "rgba(255, 196, 110, 0.22)";
          ctx.beginPath(); ctx.arc(spot[0], spot[1], 8 * spot[2], 0, Math.PI * 2); ctx.fill();
          ctx.fillStyle = "#ffd79a";
          ctx.beginPath(); ctx.arc(spot[0], spot[1], 2.6 * spot[2], 0, Math.PI * 2); ctx.fill();
          return;
        }
        solid(t.at, mesh(t.colony.id), t.colony.developed ? 0.26 : 0.2, PALETTE[t.colony.system] || PALETTE["Home system"], size);
        ctx.fillStyle = "rgba(196, 204, 232, 0.85)";
        ctx.font = "12px system-ui, sans-serif";
        ctx.textAlign = "center";
        ctx.fillText(t.colony.label, spot[0], spot[1] + 30 * spot[2] * zoom * Math.min(1, size.w / 620) + 6);
      });
    canvas.setAttribute("aria-label", "Low-poly view of " + data.colonies.length + " colonies, their lanes and " +
      data.ships.length + " ships in flight. Arrow keys turn it.");
  }

  function fetchData() {
    var fn = window.pyodide && window.pyodide.globals.get("te_do");
    if (!fn) return;
    data = JSON.parse(fn("galaxy", "{}"));
    dirty = true;
  }

  function loop(now) {
    frame = 0;
    if (panel.hidden) return;
    var dt = Math.min(100, now - (last || now));
    last = now;
    if (now - fetched > 500 || !data) { fetched = now; fetchData(); }
    if (turning && !drag && !calm()) { yaw += dt * 0.00012; dirty = true; }
    if (dirty) { dirty = false; draw(); }
    frame = window.requestAnimationFrame(loop);
  }

  function start() { if (!frame && !panel.hidden) { last = 0; fetched = 0; frame = window.requestAnimationFrame(loop); } }

  function label() {
    var spin = document.getElementById("galaxy-spin-button");
    if (spin) spin.textContent = calm() ? "Turning is off (calm settings)" : (turning ? "Stop turning" : "Start turning");
  }

  function turn(by, tilt) {
    yaw += by;
    pitch = Math.max(0.15, Math.min(1.35, pitch + (tilt || 0)));
    dirty = true;
  }

  function setOpen(open) {
    panel.hidden = !open;
    toggle.setAttribute("aria-expanded", open ? "true" : "false");
    if (open) { label(); dirty = true; start(); }
  }

  toggle.addEventListener("click", function () { setOpen(panel.hidden); });
  panel.addEventListener("click", function (event) {
    var button = event.target.closest && event.target.closest("[data-galaxy]");
    if (!button) return;
    var act = button.getAttribute("data-galaxy");
    if (act === "left") turn(-0.4);
    else if (act === "right") turn(0.4);
    else if (act === "in") zoom = Math.min(1.8, zoom * 1.2);
    else if (act === "out") zoom = Math.max(0.6, zoom / 1.2);
    else { turning = !turning; label(); }
    dirty = true;
  });
  canvas.addEventListener("keydown", function (event) {
    var keys = { ArrowLeft: [-0.2, 0], ArrowRight: [0.2, 0], ArrowUp: [0, 0.1], ArrowDown: [0, -0.1] };
    if (!keys[event.key]) return;
    event.preventDefault();
    turn(keys[event.key][0], keys[event.key][1]);
  });
  canvas.addEventListener("pointerdown", function (event) {
    drag = { x: event.clientX, y: event.clientY };
    if (canvas.setPointerCapture) canvas.setPointerCapture(event.pointerId);
  });
  canvas.addEventListener("pointermove", function (event) {
    if (!drag) return;
    turn((event.clientX - drag.x) * 0.008, (event.clientY - drag.y) * 0.005);
    drag = { x: event.clientX, y: event.clientY };
  });
  ["pointerup", "pointercancel"].forEach(function (name) { canvas.addEventListener(name, function () { drag = null; }); });
  window.addEventListener("resize", function () { dirty = true; });
  /* Esc and the PC window close button hide the panel without this file: start again when it is shown. */
  if (window.MutationObserver) {
    new window.MutationObserver(start).observe(panel, { attributes: true, attributeFilter: ["hidden"] });
  }
  window.TradeGalaxy = { open: setOpen, draw: function () { fetchData(); draw(); } };
})();
