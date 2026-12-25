/* R4-PO-1: the lantern keeper. A first-person walk through the city, drawn on a canvas with a small ray caster.
   Python holds the walk (continuum_lantern.py); this file only draws it and passes on the buttons and keys.
   Every move is one step on a press: nothing runs by itself and nothing is timed. */
(function () {
  "use strict";

  var toggle = document.getElementById("lantern-toggle-button");
  if (!toggle) return;
  var box = null, canvas = null, data = null;

  function call(action, arg) {
    var fn = window.pyodide && window.pyodide.globals.get("lantern_do");
    if (!fn) return;
    data = JSON.parse(fn(action, arg || ""));
    if (box && !box.hidden) paint();
  }

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function button(label, action, arg, disabled) {
    var node = el("button", "secondary", label);
    node.type = "button";
    node.setAttribute("data-lantern", action);
    node.setAttribute("data-arg", arg === undefined ? "" : String(arg));
    node.disabled = !!disabled;
    return node;
  }

  function build() {
    box = el("div", "lantern-walk");
    box.id = "lantern-walk";
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-modal", "true");
    box.setAttribute("aria-label", "Lantern keeper");
    box.hidden = true;
    var card = el("div", "lantern-card");
    var head = el("div", "lantern-head");
    head.appendChild(el("h2", "", "🏮 Lantern keeper"));
    head.appendChild(button("Close", "close"));
    card.appendChild(head);
    canvas = el("canvas", "lantern-view");
    canvas.setAttribute("role", "img");
    card.appendChild(canvas);
    ["lantern-where", "lantern-message"].forEach(function (name) {
      var line = el("p", name);
      line.setAttribute("aria-live", "polite");
      card.appendChild(line);
    });
    ["lantern-move", "lantern-supplies", "lantern-people"].forEach(function (name) { card.appendChild(el("div", name)); });
    box.appendChild(card);
    document.body.appendChild(box);
    box.addEventListener("click", function (event) {
      var target = event.target.closest && event.target.closest("[data-lantern]");
      if (!target) return;
      var action = target.getAttribute("data-lantern");
      if (action === "close") close(); else call(action, target.getAttribute("data-arg"));
    });
    window.addEventListener("resize", function () { if (!box.hidden) draw(); });
  }

  /* While the walk is open every key stops here, so the game's own shortcuts cannot restart the clock behind it. */
  function onKey(event) {
    event.stopPropagation();
    if (event.ctrlKey || event.metaKey || event.altKey) return;
    if (event.key === "Tab") { // the dialog keeps the keyboard while it is open
      var all = Array.prototype.filter.call(box.querySelectorAll("button"), function (b) { return !b.disabled; });
      var next = all.indexOf(document.activeElement) + (event.shiftKey ? -1 : 1);
      all[(next + all.length) % all.length].focus();
      event.preventDefault();
      return;
    }
    var keys = { ArrowUp: "forward", w: "forward", ArrowDown: "back", s: "back", ArrowLeft: "left", a: "left", ArrowRight: "right", d: "right" };
    if (event.key === "Escape") { close(); }
    else if (keys[event.key]) { call(keys[event.key]); }
    else if (event.key === "g") { call("give"); }
    else { return; }
    event.preventDefault();
  }

  function open() {
    if (!box) build();
    box.hidden = false;
    document.addEventListener("keydown", onKey, true);
    call("open");
    var first = box.querySelector('[data-lantern="forward"]');
    if (first) first.focus();
  }

  function close() {
    if (!box || box.hidden) return;
    box.hidden = true;
    document.removeEventListener("keydown", onKey, true);
    call("close");
    toggle.focus();
  }

  /* Rebuilds the buttons, keeping the keyboard on the same one. */
  function paint() {
    var focused = document.activeElement && box.contains(document.activeElement) ? document.activeElement : null;
    var key = focused && focused.getAttribute("data-lantern") ? focused.getAttribute("data-lantern") + ":" + focused.getAttribute("data-arg") : null;
    box.querySelector(".lantern-where").textContent = data.blocked || data.where;
    box.querySelector(".lantern-message").textContent = data.message;
    var move = box.querySelector(".lantern-move");
    move.textContent = "";
    [["⟲ Turn left", "left"], ["↑ Forward", "forward"], ["Turn right ⟳", "right"], ["↓ Back", "back"], ["Hand over", "give"]]
      .forEach(function (pair) { move.appendChild(button(pair[0], pair[1], "", !!data.blocked)); });
    var supplies = box.querySelector(".lantern-supplies");
    supplies.textContent = "";
    supplies.appendChild(el("p", "", "Carrying: " + (data.carry ? labelOf(data.carry) : "nothing") + ". At the storehouse you can take:"));
    var here = data.player.x === data.store[0] && data.player.y === data.store[1];
    data.supplies.forEach(function (s) {
      supplies.appendChild(button(s.label + " (" + s.cost + ")", "take", s.id, !!data.blocked || !here || !s.can));
    });
    supplies.appendChild(button("Walk me to the storehouse", "walk", "store", !!data.blocked || here));
    var people = box.querySelector(".lantern-people");
    people.textContent = "";
    people.appendChild(el("p", "", "This season's callers (" + data.visits + " deliveries made in all):"));
    data.people.forEach(function (person) {
      var row = el("p", "lantern-person", (person.done ? "✓ " : "○ ") + person.name + " " +
        (person.done ? "has what they needed." : person.asks + (person.steps ? ", " + person.steps + " steps away." : ", right here.")));
      if (!person.done) row.appendChild(button("Walk me to " + person.name, "walk", person.number, !!data.blocked));
      people.appendChild(row);
    });
    if (key) {
      var again = box.querySelector('[data-lantern="' + key.split(":")[0] + '"][data-arg="' + key.split(":")[1] + '"]');
      if (again && !again.disabled) again.focus();
      else box.querySelector('[data-lantern="close"]').focus();
    }
    draw();
  }

  function labelOf(id) {
    return data.supplies.filter(function (s) { return s.id === id; })[0].label.toLowerCase();
  }

  var VECTORS = [[0, -1], [1, 0], [0, 1], [-1, 0]];

  function wall(x, y) {
    return x < 0 || y < 0 || x >= data.size || y >= data.size || data.walls[y][x] === 1;
  }

  /* How far along (dx, dy) from (px, py) until a wall, stepping cell edge to cell edge. */
  function cast(px, py, dx, dy) {
    var x = Math.floor(px), y = Math.floor(py);
    var sx = dx < 0 ? -1 : 1, sy = dy < 0 ? -1 : 1;
    var tx = Math.abs(1 / (dx || 1e-9)), ty = Math.abs(1 / (dy || 1e-9));
    var nx = (dx < 0 ? px - x : x + 1 - px) * tx, ny = (dy < 0 ? py - y : y + 1 - py) * ty;
    var side = 0, dist = 0;
    for (var i = 0; i < 40; i++) {
      if (nx < ny) { dist = nx; nx += tx; x += sx; side = 0; }
      else { dist = ny; ny += ty; y += sy; side = 1; }
      if (wall(x, y)) break;
    }
    return { dist: dist, side: side, block: (x * 7 + y * 13) & 3 };
  }

  function draw() {
    if (!data || !canvas) return;
    var w = Math.max(240, Math.min(720, canvas.parentNode.clientWidth - 24));
    var h = Math.round(w * 0.56);
    var ratio = Math.min(2, window.devicePixelRatio || 1);
    canvas.width = Math.round(w * ratio);
    canvas.height = Math.round(h * ratio);
    canvas.style.width = w + "px";
    canvas.style.height = h + "px";
    var ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    var sky = ctx.createLinearGradient(0, 0, 0, h);
    sky.addColorStop(0, "#060914"); sky.addColorStop(0.5, "#1b2244"); sky.addColorStop(0.5, "#2a2418"); sky.addColorStop(1, "#4a3a22");
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, w, h);

    var f = VECTORS[data.player.facing], side = [-f[1], f[0]];
    var px = data.player.x + 0.5 - f[0] * 0.35, py = data.player.y + 0.5 - f[1] * 0.35;
    var depth = [], step = 3, fov = 0.72;
    var tones = [[150, 104, 70], [122, 116, 130], [112, 130, 98], [148, 126, 82]];
    for (var col = 0; col < w; col += step) {
      var cam = (2 * col / w - 1) * fov;
      var hit = cast(px, py, f[0] + side[0] * cam, f[1] + side[1] * cam);
      var tall = Math.min(h * 2, h * 0.9 / Math.max(0.05, hit.dist));
      var light = Math.max(0.12, Math.min(1, 1.35 - hit.dist / 4.5)) * (hit.side ? 0.78 : 1);
      var tone = tones[hit.block];
      ctx.fillStyle = "rgb(" + tone.map(function (c) { return Math.round(c * light); }).join(",") + ")";
      ctx.fillRect(col, h / 2 - tall / 2, step, tall);
      depth.push(hit.dist);
    }

    /* The residents and the storehouse lamp, drawn far to near and hidden behind nearer walls. */
    var marks = data.people.filter(function (p) { return !p.done; }).map(function (p) { return { x: p.x, y: p.y, name: p.name, lamp: false }; });
    marks.push({ x: data.store[0], y: data.store[1], name: "Storehouse", lamp: true });
    marks.map(function (m) {
      var rx = m.x + 0.5 - px, ry = m.y + 0.5 - py;
      return { m: m, ahead: rx * f[0] + ry * f[1], across: rx * side[0] + ry * side[1] };
    }).filter(function (s) { return s.ahead > 0.15; })
      .sort(function (a, b) { return b.ahead - a.ahead; })
      .forEach(function (s) {
        var x = w / 2 * (1 + s.across / (s.ahead * fov));
        var col = Math.floor(x / step);
        if (col < 0 || col >= depth.length || depth[col] < s.ahead) return;
        /* one label at a time where two stand in line */
        if (s.m.lamp && marks.some(function (m) { return !m.lamp && m.x === s.m.x && m.y === s.m.y; })) return;
        var size = Math.min(h * 0.55, h * 0.45 / s.ahead), floor = h / 2 + Math.min(h * 0.45, h * 0.45 / s.ahead);
        ctx.fillStyle = "rgba(255, 190, 90, 0.18)";
        ctx.beginPath(); ctx.arc(x, floor - size / 2, size * 0.6, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = s.m.lamp ? "#ffd28a" : "#e9dcc4";
        ctx.beginPath(); ctx.arc(x, floor - size * 0.78, size * 0.14, 0, Math.PI * 2); ctx.fill();
        ctx.fillRect(x - size * 0.13, floor - size * 0.62, size * 0.26, size * 0.62);
        ctx.font = "13px system-ui, sans-serif";
        ctx.textAlign = "center";
        ctx.fillStyle = "#fff3dc";
        ctx.fillText(s.m.name, x, Math.max(14, floor - size - 4));
      });

    /* Lantern light: warm in the middle, dark at the edges. */
    var glow = ctx.createRadialGradient(w / 2, h * 0.62, h * 0.1, w / 2, h * 0.62, w * 0.62);
    glow.addColorStop(0, "rgba(255, 176, 90, 0.12)"); glow.addColorStop(1, "rgba(3, 4, 12, 0.72)");
    ctx.fillStyle = glow;
    ctx.fillRect(0, 0, w, h);
    drawMap(ctx, w);
    canvas.setAttribute("aria-label", "Street view. " + data.where);
  }

  function drawMap(ctx, w) {
    var cell = w < 420 ? 6 : 8, left = w - data.size * cell - 8, top = 8;
    ctx.fillStyle = "rgba(6, 8, 18, 0.75)";
    ctx.fillRect(left - 3, top - 3, data.size * cell + 6, data.size * cell + 6);
    for (var y = 0; y < data.size; y++) {
      for (var x = 0; x < data.size; x++) {
        ctx.fillStyle = data.walls[y][x] ? "#4a4c66" : "#1c2036";
        ctx.fillRect(left + x * cell, top + y * cell, cell - 1, cell - 1);
      }
    }
    ctx.fillStyle = "#ffd28a";
    ctx.fillRect(left + data.store[0] * cell + 1, top + data.store[1] * cell + 1, cell - 3, cell - 3);
    ctx.fillStyle = "#9fe0c0";
    data.people.forEach(function (p) {
      if (p.done) return;
      ctx.beginPath(); ctx.arc(left + (p.x + 0.5) * cell, top + (p.y + 0.5) * cell, cell * 0.38, 0, Math.PI * 2); ctx.fill();
    });
    var f = VECTORS[data.player.facing], cx = left + (data.player.x + 0.5) * cell, cy = top + (data.player.y + 0.5) * cell;
    ctx.fillStyle = "#ff8f6b";
    ctx.beginPath();
    ctx.moveTo(cx + f[0] * cell * 0.7, cy + f[1] * cell * 0.7);
    ctx.lineTo(cx - f[1] * cell * 0.45 - f[0] * cell * 0.4, cy + f[0] * cell * 0.45 - f[1] * cell * 0.4);
    ctx.lineTo(cx + f[1] * cell * 0.45 - f[0] * cell * 0.4, cy - f[0] * cell * 0.45 - f[1] * cell * 0.4);
    ctx.fill();
  }

  toggle.addEventListener("click", open);
  window.ContinuumLantern = { open: open, close: close };
})();
