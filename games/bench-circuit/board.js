/* Circuit Bench: draws the pegboard, the parts on it and the behaviour table. Glue only: every judgement is the engine's answer (rules.py, circuit.py). */
(function () {
  "use strict";
  var S = 70, PAD = 35;
  var LETTERS = { button: "P", dark: "D", warm: "H", wet: "W" };
  var picked = "wire", trying = {}, levelKey = "";

  function at(p) { return { x: PAD + p[1] * S, y: PAD + p[0] * S }; }
  function ends(edge) {
    var t = edge.split("-"), r = +t[1], c = +t[2];
    return [[r, c], t[0] === "h" ? [r, c + 1] : [r + 1, c]];
  }
  function where(edge) {
    var e = ends(edge);
    return "row " + (e[0][0] + 1) + " peg " + (e[0][1] + 1) + " to row " + (e[1][0] + 1) + " peg " + (e[1][1] + 1);
  }

  function line(n, parent, a, b, cls) { return n("line", { x1: a.x, y1: a.y, x2: b.x, y2: b.y, "class": cls }, parent); }

  /* A part drawn along its edge: stubs to the pegs and a symbol in the middle. */
  function drawPart(api, root, edge, kind, info) {
    var n = window.NoyvjBench.node, e = ends(edge), a = at(e[0]), b = at(e[1]);
    var mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2, ux = (b.x - a.x) / S, uy = (b.y - a.y) / S;
    function p(along, across) { return { x: mx + ux * along - uy * across, y: my + uy * along + ux * across }; }
    var g = n("g", { "class": "part " + kind + (info.live ? " live" : "") }, root);
    if (kind === "wire") { line(n, g, a, b, "wire"); return; }
    line(n, g, a, p(-13, 0), "wire");
    line(n, g, p(13, 0), b, "wire");
    if (kind === "battery") {
      var plusFirst = info.plus[0] === e[0][0] && info.plus[1] === e[0][1];
      var sign = plusFirst ? -1 : 1;
      line(n, g, p(sign * 5, -13), p(sign * 5, 13), "plate");
      line(n, g, p(-sign * 5, -7), p(-sign * 5, 7), "plate thick");
      line(n, g, p(sign * 13, 0), p(sign * 5, 0), "wire");
      line(n, g, p(-sign * 13, 0), p(-sign * 5, 0), "wire");
      var plus = p(sign * 18, -15), minus = p(-sign * 18, -15);
      n("text", { x: plus.x, y: plus.y + 4, "text-anchor": "middle" }, g).textContent = "+";
      n("text", { x: minus.x, y: minus.y + 4, "text-anchor": "middle" }, g).textContent = "−";
    } else if (kind === "lamp") {
      n("circle", { cx: mx, cy: my, r: 13, "class": "body" }, g);
      line(n, g, { x: mx - 9, y: my - 9 }, { x: mx + 9, y: my + 9 }, "symbol");
      line(n, g, { x: mx - 9, y: my + 9 }, { x: mx + 9, y: my - 9 }, "symbol");
    } else if (kind === "bell") {
      n("path", { d: "M" + (mx - 13) + " " + (my + 9) + " Q" + (mx - 11) + " " + (my - 14) + " " + mx + " " + (my - 13) + " Q" + (mx + 11) + " " + (my - 14) + " " + (mx + 13) + " " + (my + 9) + " Z", "class": "body" }, g);
      n("circle", { cx: mx, cy: my + 12, r: 3, "class": "symbol-fill" }, g);
    } else if (kind === "motor") {
      n("circle", { cx: mx, cy: my, r: 14, "class": "body" }, g);
      n("text", { x: mx, y: my + 5, "text-anchor": "middle" }, g).textContent = info.state === "fwd" ? "M▸" : info.state === "back" ? "◂M" : "M";
      var dot = info.dot[0] === e[0][0] && info.dot[1] === e[0][1] ? p(-17, -9) : p(17, -9);
      n("circle", { cx: dot.x, cy: dot.y, r: 3.5, "class": "symbol-fill" }, g);
    } else {
      var open = !info.live;
      n("circle", { cx: p(-11, 0).x, cy: p(-11, 0).y, r: 3, "class": "symbol-fill" }, g);
      n("circle", { cx: p(11, 0).x, cy: p(11, 0).y, r: 3, "class": "symbol-fill" }, g);
      line(n, g, p(-11, 0), open ? p(9, -11) : p(11, 0), "plate");
      if (info.slash) line(n, g, p(-4, -13), p(5, 9), "symbol");
      var label = p(0, 14);
      n("text", { x: label.x, y: label.y + 4, "text-anchor": "middle", "class": "letter" }, g).textContent = info.letter;
    }
  }

  function setting(board) {
    var on = board.sensors.filter(function (s) { return trying[s.id]; }).map(function (s) { return s.id; });
    return board.combos.filter(function (c) { return c.on.join() === on.join(); })[0] || board.combos[0];
  }

  function stateWord(s) { return s === "fwd" ? "forward" : s === "back" ? "backward" : s; }

  function draw(holder, view, api) {
    var b = view.board, n = window.NoyvjBench.node;
    if (levelKey !== view.level.id) { levelKey = view.level.id; trying = {}; picked = "wire"; }
    if (!b.tray.some(function (t) { return t.part === picked; })) picked = b.tray[0].part;
    var suggested = (b.marks && b.marks.edges) || [];
    var now = setting(b), on = {};
    now.on.forEach(function (s) { on[s] = true; });

    holder.className = "beside";
    var tray = api.el("div", "tray");
    tray.setAttribute("role", "group");
    tray.setAttribute("aria-label", "Parts");
    b.tray.forEach(function (t) {
      var button = api.el("button");
      button.type = "button";
      button.dataset.key = "tray-" + t.part;
      button.setAttribute("aria-pressed", String(t.part === picked));
      if (t.left <= 0) button.className = "used";
      button.appendChild(api.el("span", null, t.name));
      button.appendChild(api.el("span", "note", t.left + " of " + t.total + " left"));
      button.addEventListener("click", function () { picked = t.part; api.redraw(); });
      tray.appendChild(button);
    });
    holder.appendChild(tray);

    var W = (b.w - 1) * S + 2 * PAD, H = (b.h - 1) * S + 2 * PAD;
    var stage = api.el("div", "pegboard");
    stage.style.maxWidth = (W * 1.1) + "px";
    stage.style.setProperty("--ratio", (W / H).toFixed(3));
    var root = n("svg", { viewBox: "0 0 " + W + " " + H, "class": "bench-svg", "aria-hidden": "true", focusable: "false" }, stage);
    for (var r = 0; r < b.h; r++) for (var c = 0; c < b.w; c++) n("circle", { cx: PAD + c * S, cy: PAD + r * S, r: 4, "class": "peg" }, root);
    b.blocked.forEach(function (edge) {
      var e = ends(edge), a = at(e[0]), z = at(e[1]), mx = (a.x + z.x) / 2, my = (a.y + z.y) / 2;
      n("path", { d: "M" + (mx - 7) + " " + (my - 7) + " l14 14 M" + (mx + 7) + " " + (my - 7) + " l-14 14", "class": "burnt" }, root);
    });
    drawPart(api, root, b.battery.edge, "battery", { plus: b.battery.plus });
    b.devices.forEach(function (d, i) {
      var state = now.short ? "off" : now.states[i];
      drawPart(api, root, d.edge, d.kind, { live: state !== "off", state: state, dot: d.dot });
    });
    Object.keys(b.placed).forEach(function (edge) {
      var part = b.placed[edge];
      if (part === "wire") { drawPart(api, root, edge, "wire", {}); return; }
      var bits = part.split("-"), closed = Boolean(on[bits[1]]) === (bits[0] === "make");
      drawPart(api, root, edge, "contact", { live: closed, slash: bits[0] === "break", letter: LETTERS[bits[1]] });
    });

    b.edges.forEach(function (edge) {
      if (edge === b.battery.edge || b.blocked.indexOf(edge) !== -1 || b.devices.some(function (d) { return d.edge === edge; })) return;
      var e = ends(edge), a = at(e[0]), z = at(e[1]);
      var button = api.el("button", "gap" + (suggested.indexOf(edge) !== -1 ? " mark" : ""));
      button.type = "button";
      button.dataset.key = "gap-" + edge;
      button.dataset.edge = edge;
      button.style.left = ((a.x + z.x) / 2 / W * 100) + "%";
      button.style.top = ((a.y + z.y) / 2 / H * 100) + "%";
      button.style.width = (S / Math.SQRT2 / W * 100) + "%";
      var part = b.placed[edge];
      button.setAttribute("aria-label", "Gap " + where(edge) + (part ? ", holds " + part.replace("-", " ") : ", empty") + (suggested.indexOf(edge) !== -1 ? ", suggested" : ""));
      button.addEventListener("click", function () {
        if (b.placed[edge]) api.move({ do: "take", edge: edge });
        else api.move({ do: "place", edge: edge, part: picked });
      });
      stage.appendChild(button);
    });
    holder.appendChild(stage);

    if (b.sensors.length) {
      var switches = api.el("div", "chips");
      switches.setAttribute("role", "group");
      switches.setAttribute("aria-label", "Try the sensors");
      b.sensors.forEach(function (s) {
        var button = api.el("button", null, s.letter + ": " + s.word + (trying[s.id] ? " (on)" : " (off)"));
        button.type = "button";
        button.dataset.key = "try-" + s.id;
        button.setAttribute("aria-pressed", String(Boolean(trying[s.id])));
        button.addEventListener("click", function () { trying[s.id] = !trying[s.id]; api.redraw(); });
        switches.appendChild(button);
      });
      holder.appendChild(switches);
    }

    var table = api.el("table", "bench-table");
    var head = api.el("tr");
    head.appendChild(api.el("th", null, "Sensors on"));
    b.devices.forEach(function (d) { head.appendChild(api.el("th", null, d.name + ": should be / is")); });
    table.appendChild(head);
    b.combos.forEach(function (combo) {
      var row = api.el("tr", combo === now ? "now" : null);
      row.appendChild(api.el("td", null, combo.on.length ? combo.on.map(function (s) { return LETTERS[s]; }).join(" + ") : "none"));
      combo.want.forEach(function (want, i) {
        var is = combo.short ? "short!" : combo.states[i], good = is === want;
        var cell = api.el("td", null, stateWord(want) + " / " + stateWord(is) + " ");
        cell.appendChild(api.el("span", good ? "ok-mark" : "no-mark", good ? "✓" : "✗"));
        row.appendChild(cell);
      });
      table.appendChild(row);
    });
    var scroll = api.el("div", "table-scroll");
    scroll.appendChild(table);
    holder.appendChild(scroll);
  }

  window.NoyvjBench.start({
    slug: "bench-circuit",
    modules: ["circuit.py", "levels.py", "rules.py"],
    words: { done: "It works.", locked: "Not yet made" },
    draw: draw,
    tutorial: [
      { title: "The bench", text: "Join the battery to the parts so each does its job. Skip any time." },
      { selector: "#board", title: "Pegs and gaps", text: "Pick a part from the tray, then tap a gap between two pegs. Tap your part again to take it back." },
      { selector: "#board", title: "The rule", text: "A lamp, motor or bell works when one end reaches + and the other reaches −. The table shows what each setting of the sensors should do." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge points at a wrong setting, then a gap. Only when you ask." },
      { title: "Begin", text: "Start with the shed lamp. Your work is saved as you go." }
    ]
  });
})();
