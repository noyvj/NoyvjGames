/* Dream game renderer spike (TODO DG-3). Plain canvas 2D, no libraries, no images.
 *
 * The idea being tested: everything that does not move (trees, ground, each
 * building with its inside) is drawn once into a small offscreen "sprite", the
 * sprites are laid out into one "backdrop" picture whenever the view changes,
 * and a standing frame is just that picture plus fire, weather and fog.
 * World units: 360 tall, ground at y = 296, one screen scrolls sideways.
 *
 * Query options: ?stage=1..3 &season=0..3 &explored=0..2 &effects=0 &town=N
 * (town adds N extra houses to test how cost grows with a large settlement).
 */
(function () {
  "use strict";

  var H = 360, GROUND = 296;
  var SEASONS = ["Spring", "Summer", "Autumn", "Winter"];
  var STAGES = ["Cabin", "Cabin and workshop", "Workshop and second floor"];
  var PAL = [
    { ground: ["#172a1c", "#1c3322", "#132318"], soil: "#100e0b", pine: ["#10291d", "#153425", "#0c2017"], leaf: ["#1d3b24", "#26482b", "#17301d"] },
    { ground: ["#132417", "#182d1c", "#0f1d13"], soil: "#100d0a", pine: ["#0d2318", "#112d1f", "#091a12"], leaf: ["#16301c", "#1d3a22", "#102516"] },
    { ground: ["#2a2012", "#342712", "#21190f"], soil: "#120d09", pine: ["#152318", "#1d2c1c", "#101b13"], leaf: ["#7a3d17", "#9a561c", "#5c2c12"] },
    { ground: ["#aebccb", "#c3d0dc", "#98a8b9"], soil: "#0f1014", pine: ["#132523", "#19302c", "#0e1c1b"], leaf: ["#20252b", "#2a3038", "#171b20"] }
  ];

  // Unexplored ground, left and right of home. Explored in this order.
  var ZONES = [
    { from: 830, to: 1200, name: "East fog", found: "a slumped caretaker machine" },
    { from: 0, to: 370, name: "West fog", found: "a broken well and a signpost" }
  ];

  var params = new URLSearchParams(location.search);
  function intParam(name, min, max, fallback) {
    var v = parseInt(params.get(name), 10);
    return Number.isFinite(v) ? Math.min(max, Math.max(min, v)) : fallback;
  }
  var reducedMotion = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  var state = {
    stage: intParam("stage", 1, 3, 1),
    season: intParam("season", 0, 3, 2),
    explored: intParam("explored", 0, 2, 0),
    effects: params.get("effects") === "0" ? false : !reducedMotion,
    town: intParam("town", 0, 60, 0),
    cam: 0 // world x at the middle of the screen, set below
  };
  function homeCam() { return state.stage === 1 ? 520 : 596; }
  state.cam = homeCam();
  var reveal = [state.explored > 0 ? 1 : 0, state.explored > 1 ? 1 : 0];

  var canvas = document.getElementById("view");
  var ctx = canvas.getContext("2d");
  var view = { cssW: 0, cssH: 0, scale: 1, dpr: 1, wide: 0 };
  var cache = new Map();

  function worldWidth() { return 1200 + state.town * 170; }

  function rng(seed) { // mulberry32: the same forest every load
    return function () {
      seed = (seed + 0x6d2b79f5) | 0;
      var t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  // ---- drawing helpers (all take a context already in world units) ----
  function poly(g, color, pts) {
    g.fillStyle = color;
    g.beginPath();
    g.moveTo(pts[0], pts[1]);
    for (var i = 2; i < pts.length; i += 2) g.lineTo(pts[i], pts[i + 1]);
    g.closePath();
    g.fill();
  }
  function box(g, color, x, y, w, h) { g.fillStyle = color; g.fillRect(x, y, w, h); }
  function facetWall(g, x, y, w, h, colors, seed) { // low-poly back wall
    var r = rng(seed), cols = Math.ceil(w / 32), rows = Math.ceil(h / 30);
    var cw = w / cols, ch = h / rows;
    for (var i = 0; i < cols; i++) {
      for (var j = 0; j < rows; j++) {
        var px = x + i * cw, py = y + j * ch;
        poly(g, colors[Math.floor(r() * colors.length)], [px, py, px + cw, py, px, py + ch]);
        poly(g, colors[Math.floor(r() * colors.length)], [px + cw, py, px + cw, py + ch, px, py + ch]);
      }
    }
  }
  function glow(g, x, y, radius, rgb, alpha) {
    var grad = g.createRadialGradient(x, y, 1, x, y, radius);
    grad.addColorStop(0, "rgba(" + rgb + "," + alpha + ")");
    grad.addColorStop(1, "rgba(" + rgb + ",0)");
    box(g, grad, x - radius, y - radius, radius * 2, radius * 2);
  }

  // Offscreen sprite: drawn once per key, at device resolution.
  function sprite(key, w, h, draw) {
    var s = cache.get(key);
    if (s) return s;
    var k = view.scale * view.dpr;
    var c = document.createElement("canvas");
    c.width = Math.max(1, Math.ceil(w * k));
    c.height = Math.max(1, Math.ceil(h * k));
    var g = c.getContext("2d");
    g.scale(k, k);
    draw(g);
    s = { canvas: c, w: c.width / k, h: c.height / k };
    cache.set(key, s);
    return s;
  }
  function put(s, x, y) { ctx.drawImage(s.canvas, x, y, s.w, s.h); }

  // ---- trees ----
  function pine(g, season, variant) {
    var c = PAL[season].pine, r = rng(100 + variant);
    box(g, "#1b130d", 27, 110, 6, 20);
    for (var t = 0; t < 4; t++) {
      var top = 6 + t * 24, half = 13 + t * 4 + r() * 4, base = top + 44;
      poly(g, c[0], [30, top, 30 - half, base, 30, base - 6]);
      poly(g, c[1 + (t % 2)], [30, top, 30 + half, base, 30, base - 6]);
      if (season === 3) poly(g, "#c9d6e2", [30, top, 30 - half * 0.45, top + 19, 30, top + 14, 30 + half * 0.4, top + 18]);
    }
  }
  function broadleaf(g, season, variant) {
    var c = PAL[season].leaf, r = rng(200 + variant);
    poly(g, "#1d140e", [27, 130, 29, 58, 33, 58, 35, 130]);
    if (season === 3) { // bare branches with a line of snow
      g.lineWidth = 2.5;
      [[31, 80, 10, 46], [31, 72, 52, 40], [31, 64, 24, 22], [31, 62, 42, 18]].forEach(function (b) {
        g.strokeStyle = "#2a2420"; g.beginPath(); g.moveTo(b[0], b[1]); g.lineTo(b[2], b[3]); g.stroke();
        g.strokeStyle = "#b9c7d4"; g.beginPath(); g.moveTo((b[0] + b[2]) / 2, (b[1] + b[3]) / 2 - 2); g.lineTo(b[2], b[3] - 2); g.stroke();
      });
      return;
    }
    var clumps = season === 2 ? 6 : 8; // autumn is thinning out
    for (var i = 0; i < clumps; i++) {
      var x = 16 + r() * 28, y = 24 + r() * 52, s = 12 + r() * 8;
      poly(g, c[i % 3], [x - s, y, x - s * 0.4, y - s, x + s * 0.7, y - s * 0.7, x + s, y + s * 0.2, x + s * 0.2, y + s * 0.8, x - s * 0.7, y + s * 0.6]);
    }
  }
  function treeSprite(kind, variant) {
    return sprite(kind + variant + ":" + state.season, 60, 130, function (g) {
      (kind === "pine" ? pine : broadleaf)(g, state.season, variant);
    });
  }
  function forest(seed, from, to, step) {
    var r = rng(seed), list = [];
    for (var x = from; x < to; x += step * (0.6 + r() * 0.8)) {
      list.push({ x: x, kind: r() < 0.62 ? "pine" : "leaf", v: Math.floor(r() * 3), s: 0.75 + r() * 0.5 });
    }
    return list;
  }
  var farTrees = forest(7, -100, 12000, 26);
  var nearTrees = forest(31, -40, 12000, 74);

  function drawTrees(list, offset, camLeft, visible, scaleY, alpha) {
    ctx.globalAlpha = alpha;
    var limit = worldWidth();
    for (var i = 0; i < list.length; i++) {
      var t = list[i];
      if (t.x > limit) break;
      var x = t.x - camLeft * offset, s = t.s * scaleY;
      if (x > visible || x + 60 * s < 0) continue;
      var sp = treeSprite(t.kind, t.v);
      ctx.drawImage(sp.canvas, x, GROUND + 3 - 130 * s, sp.w * s, sp.h * s);
    }
    ctx.globalAlpha = 1;
  }

  // ---- buildings, cut open so the inside shows ----
  var WOOD = ["#4a3424", "#53392a", "#432e20", "#5a402c"];
  var SHOP = ["#3c3a33", "#45423a", "#35332d", "#4b473d"];

  function snowRoof(g, pts) { // white strip along the two roof slopes
    g.strokeStyle = "#d8e4ee"; g.lineWidth = 6; g.lineJoin = "round";
    g.beginPath(); g.moveTo(pts[0], pts[1]); g.lineTo(pts[2], pts[3]); g.lineTo(pts[4], pts[5]); g.stroke();
  }
  function roof(g, x0, peakX, x1, eaveY, peakY, season) {
    poly(g, "#2b1b17", [x0 - 12, eaveY + 2, peakX, peakY, peakX, peakY + 10, x0 + 2, eaveY + 2]);
    poly(g, "#38241d", [x1 + 12, eaveY + 2, peakX, peakY, peakX, peakY + 10, x1 - 2, eaveY + 2]);
    poly(g, "#241913", [x0 + 2, eaveY, peakX, peakY + 10, x1 - 2, eaveY]); // gable
    poly(g, "#1c130f", [peakX, peakY + 10, x1 - 2, eaveY, peakX, eaveY]);
    if (season === 3) snowRoof(g, [x0 - 12, eaveY, peakX, peakY - 1, x1 + 12, eaveY]);
  }
  function windowPane(g, x, y) {
    box(g, "#2a1c12", x - 3, y - 3, 30, 28);
    box(g, "#132238", x, y, 24, 22);
    poly(g, "#1b3150", [x, y, x + 14, y, x, y + 14]);
    box(g, "#2a1c12", x + 11, y, 2, 22);
  }
  function hangingLamp(g, x, ceil) {
    glow(g, x, ceil + 20, 62, "255,190,100", 0.42);
    box(g, "#141414", x - 0.5, ceil, 1, 14);
    poly(g, "#ffd995", [x - 4, ceil + 14, x + 4, ceil + 14, x + 6, ceil + 22, x - 6, ceil + 22]);
    box(g, "#2b2b2b", x - 5, ceil + 12, 10, 3);
  }
  function books(g, x, y, n, seed) {
    var r = rng(seed), colors = ["#7a3b32", "#2f5a63", "#8a7440", "#4d3d6b", "#3f6045"];
    for (var i = 0; i < n; i++) {
      var h = 9 + r() * 5;
      box(g, colors[Math.floor(r() * colors.length)], x + i * 4.4, y - h, 3.6, h);
    }
  }

  // Sprite box: 180 x 230, ground at y = 216, building from x = 10 to 170.
  function cabin(g, floors, season) {
    var x = 10, w = 160, base = 216, fh = 80;
    var top = base - fh * floors;
    roof(g, x, x + w / 2, x + w, top, top - 42, season);
    // chimney, cut open above the hearth
    box(g, "#3a3a3f", x + 116, top - 50, 16, 34);
    box(g, "#4a4a50", x + 113, top - 54, 22, 6);
    if (season === 3) box(g, "#d8e4ee", x + 113, top - 58, 22, 5);
    facetWall(g, x, top, w, base - top, WOOD, 11 + floors);

    // ground floor: bed, table with the ledger, hearth, door
    var y = base;
    windowPane(g, x + 20, y - 66);
    box(g, "#2a1a10", x + 8, y - 22, 6, 22);
    box(g, "#2a1a10", x + 8, y - 12, 48, 6);
    poly(g, "#6d3a3a", [x + 14, y - 18, x + 54, y - 17, x + 54, y - 11, x + 14, y - 11]);
    box(g, "#cfc6b4", x + 14, y - 21, 11, 6);
    box(g, "#2a1a10", x + 52, y - 9, 4, 9);
    box(g, "#7a5636", x + 66, y - 20, 34, 4);
    box(g, "#4a321f", x + 69, y - 16, 3, 16);
    box(g, "#4a321f", x + 94, y - 16, 3, 16);
    poly(g, "#efe4c8", [x + 74, y - 25, x + 83, y - 23, x + 83, y - 20, x + 74, y - 21]); // the ledger
    poly(g, "#dccfae", [x + 92, y - 25, x + 83, y - 23, x + 83, y - 20, x + 92, y - 21]);
    // stone hearth (flames are drawn live)
    glow(g, x + 124, y - 14, 58, "255,130,50", 0.45);
    poly(g, "#55555c", [x + 106, y, x + 108, y - 40, x + 140, y - 40, x + 142, y]);
    poly(g, "#64646b", [x + 106, y - 40, x + 142, y - 40, x + 134, y - 48, x + 114, y - 48]);
    poly(g, "#120d0b", [x + 113, y, x + 114, y - 24, x + 124, y - 30, x + 134, y - 24, x + 135, y]);
    box(g, "#3a2417", x + 116, y - 5, 16, 4);
    // door to the outside (right wall)
    box(g, "#2a1a10", x + w - 14, y - 46, 12, 46);
    box(g, "#d2a75a", x + w - 12, y - 22, 2, 3);
    hangingLamp(g, x + 62, y - fh);

    if (floors > 1) {
      var y2 = base - fh;
      box(g, "#2b1c11", x, y2 - 2, w, 7);
      // ladder through a hatch
      box(g, "#120d0b", x + 134, y2 - 2, 20, 7);
      for (var i = 0; i < 2; i++) box(g, "#8a6a45", x + 137 + i * 12, y2 - 16, 2.5, 66);
      for (var j = 0; j < 7; j++) box(g, "#8a6a45", x + 137, y2 - 10 + j * 9, 14, 2);
      windowPane(g, x + 92, y2 - 62);
      // study: shelves for found pages, and a desk
      box(g, "#2a1a10", x + 10, y2 - 58, 50, 58);
      [y2 - 40, y2 - 21, y2 - 2].forEach(function (sy, n) {
        box(g, "#6b4a30", x + 12, sy, 46, 3);
        books(g, x + 14, sy, 8 - n * 2, 40 + n);
      });
      poly(g, "#efe4c8", [x + 44, y2 - 12, x + 54, y2 - 10, x + 52, y2 - 2, x + 42, y2 - 4]);
      box(g, "#7a5636", x + 70, y2 - 18, 40, 4);
      box(g, "#4a321f", x + 73, y2 - 14, 3, 14);
      box(g, "#4a321f", x + 104, y2 - 14, 3, 14);
      box(g, "#efe4c8", x + 80, y2 - 21, 16, 3);
      hangingLamp(g, x + 76, y2 - fh + 2);
    }
    // cut edges: floor, side walls
    box(g, "#8a6844", x - 4, base, w + 8, 6);
    box(g, "#9b764e", x - 4, top - 2, 6, base - top + 2);
    box(g, "#9b764e", x + w - 2, top - 2, 6, base - top - 46);
  }

  function person(g, x, y) { // the builder: flat cap, short beard, apron
    poly(g, "#22303a", [x - 6, y, x - 5, y - 15, x + 5, y - 15, x + 6, y, x + 2, y, x, y - 9, x - 2, y]);
    poly(g, "#5d6b4a", [x - 9, y - 15, x - 7, y - 32, x + 7, y - 32, x + 9, y - 15]);
    poly(g, "#9a7448", [x - 5, y - 27, x + 5, y - 27, x + 6, y - 14, x - 6, y - 14]);
    poly(g, "#c99a74", [x - 5, y - 33, x - 4, y - 42, x + 4, y - 42, x + 5, y - 33]);
    poly(g, "#5a3a24", [x - 5, y - 36, x + 5, y - 36, x, y - 29]);
    poly(g, "#7a3b32", [x - 6, y - 41, x - 4, y - 46, x + 5, y - 45, x + 9, y - 41]);
  }

  function workshop(g, season) {
    var x = 10, w = 144, base = 216, top = base - 84;
    roof(g, x, x + w * 0.42, x + w, top, top - 30, season);
    facetWall(g, x, top, w, base - top, SHOP, 23);
    windowPane(g, x + 104, top + 16);
    // tool rack
    box(g, "#2a1a10", x + 12, top + 12, 56, 4);
    [[18, 20], [30, 26], [43, 16], [56, 23]].forEach(function (t, i) {
      box(g, "#a9b2b8", x + t[0], top + 16, 2.5, t[1]);
      if (i % 2) poly(g, "#8d969c", [x + t[0] - 5, top + 16 + t[1], x + t[0] + 8, top + 16 + t[1], x + t[0] + 4, top + 25 + t[1]]);
      else box(g, "#7b848a", x + t[0] - 4, top + 14 + t[1], 11, 6);
    });
    // bench, saw, shavings
    box(g, "#8a6238", x + 12, base - 30, 60, 6);
    box(g, "#4a321f", x + 16, base - 24, 5, 24);
    box(g, "#4a321f", x + 62, base - 24, 5, 24);
    box(g, "#b98a52", x + 24, base - 35, 30, 5);
    poly(g, "#aeb6bd", [x + 56, base - 31, x + 70, base - 40, x + 72, base - 37, x + 59, base - 30]);
    // timber stack
    for (var i = 0; i < 9; i++) {
      var col = i % 4, row = Math.floor(i / 4);
      var cx = x + 108 + col * 9 + row * 4, cy = base - 6 - row * 9;
      poly(g, "#8a6238", [cx - 4.5, cy, cx - 2, cy - 4.5, cx + 2, cy - 4.5, cx + 4.5, cy, cx + 2, cy + 4.5, cx - 2, cy + 4.5]);
      box(g, "#c99a62", cx - 1.5, cy - 1.5, 3, 3);
    }
    person(g, x + 90, base);
    hangingLamp(g, x + 66, top);
    box(g, "#6f665a", x - 4, base, w + 8, 6);
    box(g, "#8c8272", x + w - 2, top - 2, 6, base - top + 2);
    box(g, "#8c8272", x - 4, top - 2, 6, base - top - 46);
  }

  // ---- what waits in the fog (ground at y = 140 in a 170 x 150 sprite) ----
  function caretaker(g, season) { // original design: lantern head, kettle body, rake arm
    var y = 140;
    poly(g, "#2a2018", [118, y, 122, y - 46, 140, y - 50, 144, y]); // stump it leans on
    poly(g, "#3a2c20", [122, y - 46, 140, y - 50, 134, y - 42]);
    poly(g, "#4c5a58", [50, y, 44, y - 8, 70, y - 22, 76, y - 14]); // folded legs
    poly(g, "#3d4947", [96, y - 16, 124, y - 4, 120, y, 90, y - 8]);
    poly(g, "#66756f", [68, y - 18, 72, y - 52, 92, y - 66, 116, y - 56, 118, y - 26, 98, y - 12]);
    poly(g, "#4f5c58", [92, y - 66, 116, y - 56, 118, y - 26, 98, y - 40]);
    poly(g, "#8a5a36", [78, y - 34, 90, y - 40, 92, y - 28, 82, y - 24]); // rust patch
    poly(g, "#5a6864", [86, y - 62, 66, y - 82, 70, y - 86, 92, y - 66]); // bent neck
    glow(g, 60, y - 84, 34, "110,230,210", 0.4);
    poly(g, "#788883", [48, y - 92, 62, y - 102, 76, y - 94, 72, y - 74, 54, y - 74]);
    poly(g, "#8ff0dc", [55, y - 88, 63, y - 91, 68, y - 84, 61, y - 79]);
    g.strokeStyle = "#5a6864"; g.lineWidth = 4; // long arm ending in a rake
    g.beginPath(); g.moveTo(80, y - 46); g.lineTo(46, y - 34); g.lineTo(22, y - 6); g.stroke();
    box(g, "#8a5a36", 8, y - 7, 28, 3);
    for (var i = 0; i < 5; i++) box(g, "#8a5a36", 9 + i * 6, y - 5, 2, 6);
    poly(g, season === 3 ? "#d8e4ee" : "#3f6b40", [76, y - 56, 90, y - 66, 106, y - 61, 92, y - 58]); // moss or snow
    poly(g, "#efe4c8", [146, y - 8, 158, y - 11, 161, y - 3, 149, y]); // a loose ledger page
  }
  function well(g, season) {
    var y = 140, snow = "#d8e4ee";
    poly(g, "#4e4e55", [40, y, 44, y - 30, 92, y - 30, 96, y]);
    poly(g, "#5f5f66", [44, y - 30, 68, y - 36, 92, y - 30, 68, y - 25]);
    poly(g, "#090a0d", [52, y - 30, 68, y - 33, 84, y - 30, 68, y - 27]);
    box(g, "#33261b", 46, y - 74, 5, 44);
    poly(g, "#33261b", [85, y - 30, 88, y - 58, 93, y - 56, 90, y - 30]);
    poly(g, "#2b1b17", [36, y - 68, 58, y - 90, 80, y - 70, 70, y - 66]);
    if (season === 3) poly(g, snow, [36, y - 69, 58, y - 92, 80, y - 71, 58, y - 85]);
    box(g, "#3a2c20", 128, y - 58, 5, 58);
    poly(g, "#6b5238", [110, y - 56, 140, y - 58, 148, y - 50, 140, y - 43, 112, y - 44]);
    box(g, "#2b2016", 118, y - 52, 18, 2);
  }

  // ---- static backdrop and ground ----
  function skySprite(visible) {
    return sprite("sky:" + Math.round(visible), visible, H, function (g) {
      var grad = g.createLinearGradient(0, 0, 0, GROUND);
      grad.addColorStop(0, "#05080f");
      grad.addColorStop(1, "#16222c");
      box(g, grad, 0, 0, visible, H);
      var r = rng(5);
      for (var i = 0; i < visible / 9; i++) box(g, "rgba(210,225,255," + (0.25 + r() * 0.55) + ")", r() * visible, r() * 130, 1.4, 1.4);
      glow(g, visible - 62, 54, 46, "200,215,240", 0.25);
      poly(g, "#d5deea", [visible - 74, 48, visible - 64, 40, visible - 53, 45, visible - 50, 56, visible - 58, 66, visible - 71, 63]);
      poly(g, "#b9c5d6", [visible - 64, 40, visible - 53, 45, visible - 50, 56, visible - 62, 52]);
    });
  }
  function groundTile() {
    return sprite("ground:" + state.season, 200, H - GROUND + 2, function (g) {
      var p = PAL[state.season], r = rng(77);
      box(g, p.soil, 0, 0, 200, 70);
      for (var i = 0; i < 26; i++) { // stones in the cut soil
        var x = 4 + r() * 190, y = 18 + r() * 42, s = 2 + r() * 4;
        poly(g, "#1d1a17", [x - s, y, x, y - s * 0.7, x + s, y, x, y + s * 0.6]);
      }
      var px = 0, py = 12;
      for (var j = 1; j <= 10; j++) { // faceted turf
        var nx = j * 20, ny = j === 10 ? 12 : 9 + r() * 8;
        poly(g, p.ground[j % 3], [px, 1, nx, 1, nx, ny, px, py]);
        px = nx; py = ny;
      }
      if (state.season === 2) {
        for (var k = 0; k < 34; k++) {
          var lx = r() * 196, ly = 1 + r() * 5;
          poly(g, k % 2 ? "#a8601f" : "#8a3f16", [lx, ly, lx + 3, ly - 2, lx + 6, ly, lx + 3, ly + 2]);
        }
      }
    });
  }
  function puffSprite(dense) {
    return sprite(dense ? "puff-dense" : "puff-thin", 160, 90, function (g) {
      g.translate(80, 45);
      g.scale(1, 0.56);
      glow(g, 0, 0, 80, dense ? "56,72,84" : "110,134,148", dense ? 0.95 : 0.3);
    });
  }

  // ---- live layers ----
  function flames(x, y, t) {
    var f = state.effects ? Math.sin(t * 9) * 2.2 + Math.sin(t * 23) * 1.2 : 0;
    poly(ctx, "#ff7a2a", [x - 7, y, x - 4, y - 10 - f, x - 1, y - 6, x + 2, y - 17 + f, x + 5, y - 7, x + 7, y - 11 - f * 0.5, x + 8, y]);
    poly(ctx, "#ffd36b", [x - 3, y, x + 1, y - 9 + f * 0.5, x + 4, y]);
  }
  function weather(visible, t) {
    if (!state.effects) return;
    var s = state.season;
    var count = [14, 12, 34, 70][s];
    var r = rng(900 + s);
    for (var i = 0; i < count; i++) {
      var sx = r() * (visible + 40), sy = r() * GROUND, speed = 0.5 + r(), phase = r() * 6.28;
      if (s === 1) { // fireflies hover
        var a = 0.35 + 0.35 * Math.sin(t * 2 * speed + phase);
        box(ctx, "rgba(230,255,140," + a.toFixed(2) + ")", (sx + Math.sin(t * speed + phase) * 12) % visible, 180 + (sy % 100) + Math.cos(t * speed + phase) * 6, 2.2, 2.2);
        continue;
      }
      var fall = [16, 0, 24, 30][s] * speed;
      var y = (sy + t * fall) % GROUND;
      var x = (sx + Math.sin(t * speed + phase) * (s === 3 ? 6 : 16) + visible + 40) % (visible + 40) - 20;
      if (s === 3) box(ctx, "#dbe7f2", x, y, 2.2, 2.2);
      else {
        var w = 3.2 + Math.sin(t * 3 * speed + phase) * 2.4; // tumbling
        poly(ctx, s === 2 ? (i % 2 ? "#c56f24" : "#9a4a18") : "#d8c3cc", [x - w, y, x, y - 2.4, x + w, y, x, y + 2.4]);
      }
    }
  }
  function thinFog(visible, camLeft, drift) {
    var puff = puffSprite(false);
    var span = visible + 200;
    for (var i = 0; i < 7; i++) {
      var x = ((i * 137 + drift * (1 + (i % 3) * 0.4) - camLeft * 0.8) % span + span) % span - 160;
      put(puff, x, GROUND - 60 + (i % 3) * 14);
    }
  }
  function denseFog(camLeft, visible, t) {
    var puff = puffSprite(true);
    var drift = state.effects ? Math.sin(t * 0.4) * 9 : 0;
    ZONES.forEach(function (z, i) {
      var alpha = 1 - reveal[i];
      var from = z.from - camLeft;
      var to = (z.to === 1200 ? worldWidth() : z.to) - camLeft;
      if (state.town && i === 0) to = Math.min(to, 1200 - camLeft);
      if (alpha <= 0 || to < -80 || from > visible + 80) return;
      var a = Math.max(from, -80), b = Math.min(to, visible + 80);
      // solid body with a soft inner edge, then puffs for shape
      var grad = ctx.createLinearGradient(from, 0, to, 0);
      var soft = Math.min(0.3, 90 / (to - from));
      grad.addColorStop(0, i === 0 ? "rgba(36,49,60,0)" : "rgba(36,49,60,.97)");
      grad.addColorStop(soft, "rgba(36,49,60,.97)");
      grad.addColorStop(1 - soft, "rgba(36,49,60,.97)");
      grad.addColorStop(1, i === 0 ? "rgba(36,49,60,.97)" : "rgba(36,49,60,0)");
      ctx.globalAlpha = alpha;
      box(ctx, grad, a, 0, b - a, H);
      for (var n = 0; n < 14; n++) {
        var px = from + ((n * 83) % Math.max(1, z.to - z.from - 100)) + drift * (n % 2 ? 1 : -1) - 20;
        if (px > visible || px < -160) continue;
        put(puff, px, 40 + ((n * 97) % 250));
      }
      ctx.fillStyle = "#e3ecf2";
      ctx.font = "600 14px system-ui, sans-serif";
      ctx.textAlign = "center";
      var mid = (z.from + z.to) / 2 - camLeft;
      ctx.fillText("Unexplored", mid, 150);
      ctx.fillText("(tap to clear)", mid, 168);
      ctx.globalAlpha = 1;
    });
  }

  // ---- one frame ----
  function visibleUnits() { return view.cssW / view.scale; }
  function clampCam() {
    var half = visibleUnits() / 2;
    state.cam = visibleUnits() >= worldWidth() ? worldWidth() / 2 : Math.min(worldWidth() - half, Math.max(half, state.cam));
  }
  // Everything that stands still, repainted only when the view or world changes.
  var back = document.createElement("canvas"), backCtx = back.getContext("2d"), backKey = "";
  function homeSprites() {
    var floors = state.stage >= 3 ? 2 : 1;
    return {
      cab: sprite("cabin" + floors + ":" + state.season, 180, 230, function (g) { cabin(g, floors, state.season); }),
      shop: state.stage >= 2 || state.town ? sprite("shop:" + state.season, 180, 230, function (g) { workshop(g, state.season); }) : null
    };
  }
  function street(camLeft, visible, each) { // the stress test houses
    for (var n = 0; n < state.town; n++) {
      var hx = 1200 + n * 170 - camLeft;
      if (hx <= visible && hx + 180 >= 0) each(hx, n);
    }
  }
  function paintBackdrop(camLeft, visible) {
    put(skySprite(visible), 0, 0);
    drawTrees(farTrees, 0.55, camLeft, visible, 1.15, 0.55);
    thinFog(visible, camLeft * 0.5, 0);
    drawTrees(nearTrees, 1, camLeft, visible, 1, 1);

    var tile = groundTile();
    for (var gx = -(camLeft % 200) - 200; gx < visible; gx += 200) ctx.drawImage(tile.canvas, gx, GROUND - 1, tile.w + 0.5, tile.h);

    // things out in the fog are only drawn once their zone starts clearing
    if (reveal[0] > 0) put(sprite("caretaker:" + state.season, 170, 150, function (g) { caretaker(g, state.season); }), 900 - camLeft, GROUND - 139);
    if (reveal[1] > 0) put(sprite("well:" + state.season, 170, 150, function (g) { well(g, state.season); }), 130 - camLeft, GROUND - 139);

    var b = homeSprites();
    put(b.cab, 430 - camLeft, GROUND - 216);
    if (state.stage >= 2) put(b.shop, 602 - camLeft, GROUND - 216);
    street(camLeft, visible, function (hx, n) { put(n % 2 ? b.shop : b.cab, hx, GROUND - 216); });
  }
  function draw(t) {
    var k = view.scale * view.dpr, visible = visibleUnits();
    var camLeft = state.cam - visible / 2;
    var key = [camLeft.toFixed(2), state.season, state.stage, state.town, reveal[0] > 0, reveal[1] > 0, canvas.width, canvas.height].join();
    if (key !== backKey) {
      back.width = canvas.width;
      back.height = canvas.height;
      backCtx.setTransform(k, 0, 0, k, 0, 0);
      var screen = ctx;
      ctx = backCtx;
      paintBackdrop(camLeft, visible);
      ctx = screen;
      backKey = key;
    }
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.drawImage(back, 0, 0);
    ctx.setTransform(k, 0, 0, k, 0, 0);
    flames(564 - camLeft, GROUND - 3, t);
    street(camLeft, visible, function (hx, n) { if (!(n % 2)) flames(hx + 134, GROUND - 3, t + n); });
    thinFog(visible, camLeft, state.effects ? t * 5 : 0);
    weather(visible, t);
    denseFog(camLeft, visible, t);
  }

  // ---- loop: 30 fps while something moves, otherwise only on change ----
  var raf = 0, last = 0, dirty = true, counter = null;
  function animating() { return state.effects || reveal.some(function (v, i) { return v < (state.explored > i ? 1 : 0); }); }
  function frame(now) {
    raf = 0;
    if (counter) counter(now);
    if (dirty || now - last >= 31) {
      var dt = Math.min(0.1, (now - last) / 1000);
      for (var i = 0; i < reveal.length; i++) {
        if (state.explored > i && reveal[i] < 1) reveal[i] = state.effects ? Math.min(1, reveal[i] + dt / 1.6) : 1;
      }
      last = now;
      dirty = false;
      draw(now / 1000);
    }
    if (animating()) schedule();
  }
  function schedule() { if (!raf) raf = requestAnimationFrame(frame); }
  function redraw() { dirty = true; schedule(); }

  // ---- interface ----
  var statusEl = document.getElementById("status");
  function describe() {
    var found = ZONES.slice(0, state.explored).map(function (z) { return z.found; });
    var text = STAGES[state.stage - 1] + ". " + SEASONS[state.season] + ". Fog cleared: " + state.explored + " of 2." +
      (found.length ? " Found " + found.join(", and ") + "." : "");
    statusEl.textContent = text;
    canvas.setAttribute("aria-label", "Cross-section of a settlement in a dark forest. " + text);
    document.getElementById("effects").setAttribute("aria-pressed", String(state.effects));
    document.getElementById("effects").textContent = state.effects ? "Effects on" : "Effects off";
    document.getElementById("explore").disabled = state.explored >= ZONES.length;
  }
  function changed() { clampCam(); describe(); redraw(); }
  function explore() {
    if (state.explored >= ZONES.length) return;
    var zone = ZONES[state.explored];
    state.explored += 1;
    state.cam = zone.from > 500 ? 985 : 210;
    changed();
  }
  function resize() {
    var w = canvas.clientWidth;
    if (!w) return;
    view.cssW = w;
    view.dpr = Math.min(2, window.devicePixelRatio || 1); // 3x phones: 2x is enough for flat shapes
    view.scale = Math.max(0.8, Math.min(1.5, w / 420));
    view.cssH = Math.round(H * view.scale);
    canvas.style.height = view.cssH + "px";
    canvas.width = Math.round(w * view.dpr);
    canvas.height = Math.round(view.cssH * view.dpr);
    cache.clear();
    changed();
  }

  document.getElementById("left").onclick = function () { state.cam -= 150; changed(); };
  document.getElementById("right").onclick = function () { state.cam += 150; changed(); };
  document.getElementById("grow").onclick = function () { state.stage = state.stage % 3 + 1; state.cam = homeCam(); changed(); };
  document.getElementById("season").onclick = function () { state.season = (state.season + 1) % 4; cache.clear(); changed(); };
  document.getElementById("explore").onclick = explore;
  document.getElementById("effects").onclick = function () { state.effects = !state.effects; changed(); };
  document.getElementById("reset").onclick = function () { state.explored = 0; reveal = [0, 0]; state.stage = 1; state.cam = homeCam(); changed(); };

  var drag = null;
  canvas.addEventListener("pointerdown", function (e) { drag = { x: e.clientX, cam: state.cam, moved: 0 }; canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener("pointermove", function (e) {
    if (!drag) return;
    var dx = e.clientX - drag.x;
    drag.moved = Math.max(drag.moved, Math.abs(dx));
    state.cam = drag.cam - dx / view.scale;
    changed();
  });
  canvas.addEventListener("pointerup", function (e) {
    if (drag && drag.moved < 8 && state.explored < ZONES.length) {
      var rect = canvas.getBoundingClientRect();
      var wx = state.cam - visibleUnits() / 2 + (e.clientX - rect.left) / view.scale;
      var z = ZONES[state.explored];
      if (wx >= z.from && wx <= z.to) explore();
    }
    drag = null;
  });
  canvas.addEventListener("pointercancel", function () { drag = null; });
  canvas.addEventListener("keydown", function (e) {
    if (e.key === "ArrowLeft") state.cam -= 40;
    else if (e.key === "ArrowRight") state.cam += 40;
    else return;
    e.preventDefault();
    changed();
  });

  // ---- cost measurement ----
  function flush() { ctx.getImageData(0, 0, 1, 1); } // makes the browser finish the drawing before we stop the clock
  function median(list) { list.sort(function (p, q) { return p - q; }); return +list[Math.floor(list.length / 2)].toFixed(2); }
  function timed(fn) { var a = performance.now(); fn(); flush(); return performance.now() - a; }
  function measure() {
    var wasEffects = state.effects;
    state.effects = true;
    cache.clear();
    backKey = "";
    var rebuild = timed(function () { draw(1); });
    var still = [], panning = [];
    for (var i = 0; i < 40; i++) still.push(timed(function () { draw(1 + i / 30); }));
    for (var j = 0; j < 40; j++) panning.push(timed(function () { backKey = ""; draw(1 + j / 30); }));
    var pixels = back.width * back.height;
    cache.forEach(function (s) { pixels += s.canvas.width * s.canvas.height; });
    var result = {
      width: view.cssW, dpr: view.dpr, town: state.town,
      firstDrawMs: +rebuild.toFixed(1),
      stillMs: median(still),
      panMs: median(panning),
      sprites: cache.size,
      pictureMB: +(pixels * 4 / 1048576).toFixed(1)
    };
    return new Promise(function (resolve) { // then two seconds of the real animation loop
      var n = 0, first = 0, prev = 0, worst = 0, begun = performance.now();
      counter = function (now) {
        if (now - begun < 1500) return; // let the backlog from the timing runs drain
        if (!first) first = now;
        if (prev) worst = Math.max(worst, now - prev);
        prev = now;
        n += 1;
        if (now - first < 2000) return;
        counter = null;
        result.screenFps = Math.round((n - 1) * 1000 / (now - first));
        result.worstGapMs = Math.round(worst);
        state.effects = wasEffects;
        changed();
        resolve(result);
      };
      redraw();
    });
  }
  document.getElementById("measure").onclick = function () {
    var out = document.getElementById("report");
    out.textContent = "Measuring for about 5 seconds...";
    setTimeout(function () {
      measure().then(function (r) {
        out.textContent = "Frame standing still: " + r.stillMs + " ms, while scrolling: " + r.panMs + " ms (budget at 30 fps is 33 ms)\n" +
          "First draw: " + r.firstDrawMs + " ms\nScreen rate: " + r.screenFps + " per second, worst gap " + r.worstGapMs + " ms\n" +
          "Cached pictures: " + r.sprites + " sprites, about " + r.pictureMB + " MB\nWidth " + r.width + " px at " + r.dpr + "x";
      });
    }, 50);
  };

  window.dgSpike = { state: state, measure: measure, redraw: changed, reveal: function () { return reveal.slice(); } };
  window.addEventListener("resize", function () { if (canvas.clientWidth !== view.cssW) resize(); });
  resize();
})();
