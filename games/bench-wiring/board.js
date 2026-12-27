/* Wiring Diagram: draws the schematic, the board and its wires. Glue only: every judgement is the engine's answer (rules.py, wiring.py). */
(function () {
  "use strict";
  var S = 62;
  var first = null, levelKey = "";
  var WORDS = { battery: "battery", switch: "switch", lamp: "lamp", motor: "motor", buzzer: "buzzer", resistor: "resistor", fuse: "fuse", sensor: "sensor" };

  function symbol(n, g, type, x, y) {
    if (type === "battery") { n("path", { d: "M" + (x - 3) + " " + (y - 10) + " v20 M" + (x + 4) + " " + (y - 6) + " v12 M" + (x - 16) + " " + y + " h13 M" + (x + 4) + " " + y + " h12", "class": "sym" }, g); return; }
    n("path", { d: "M" + (x - 16) + " " + y + " h6 M" + (x + 10) + " " + y + " h6", "class": "sym" }, g);
    if (type === "lamp") { n("circle", { cx: x, cy: y, r: 10, "class": "sym" }, g); n("path", { d: "M" + (x - 7) + " " + (y - 7) + " l14 14 M" + (x + 7) + " " + (y - 7) + " l-14 14", "class": "sym" }, g); }
    else if (type === "motor" || type === "buzzer" || type === "sensor") { n("circle", { cx: x, cy: y, r: 10, "class": "sym" }, g); n("text", { x: x, y: y + 4, "text-anchor": "middle" }, g).textContent = type === "motor" ? "M" : type === "buzzer" ? "Z" : "T"; }
    else if (type === "switch") { n("path", { d: "M" + (x - 10) + " " + y + " L" + (x + 8) + " " + (y - 10), "class": "sym" }, g); n("circle", { cx: x - 10, cy: y, r: 2, "class": "dot" }, g); n("circle", { cx: x + 10, cy: y, r: 2, "class": "dot" }, g); }
    else if (type === "fuse") { n("rect", { x: x - 10, y: y - 6, width: 20, height: 12, "class": "sym" }, g); n("path", { d: "M" + (x - 10) + " " + y + " h20", "class": "sym" }, g); }
    else n("rect", { x: x - 10, y: y - 6, width: 20, height: 12, "class": "sym" }, g);
  }

  /* Parts in rows, nets as upright rails: a screw's line runs from its side of the part across to its rail. */
  function schematic(api, b) {
    var n = window.NoyvjBench.node, RAIL = 26, ROW = 46, LEFT = 124;
    var W = LEFT + b.nets * RAIL + 8, H = b.parts.length * ROW + 28;
    var box = api.el("div", "schematic");
    var root = n("svg", { viewBox: "0 0 " + W + " " + H, "class": "bench-svg", role: "img" }, box);
    root.style.maxWidth = W * 1.35 + "px";
    root.setAttribute("aria-label", "Schematic. " + words(b).join(". "));
    for (var i = 1; i <= b.nets; i++) {
      var x = LEFT + (i - 0.5) * RAIL;
      n("line", { x1: x, y1: 22, x2: x, y2: H - 4, "class": "rail r" + (i % 4) }, root);
      n("text", { x: x, y: 15, "text-anchor": "middle" }, root).textContent = i;
    }
    b.parts.forEach(function (p, row) {
      var y = 28 + row * ROW + 18, g = n("g", {}, root);
      n("text", { x: 4, y: y + 4 }, g).textContent = p.tag;
      symbol(n, g, p.type, 70, y);
      [0, 1].forEach(function (side) {
        var from = side ? 86 : 54, at = y + (side ? 9 : -9);
        n("path", { d: "M" + from + " " + y + " V" + at, "class": "lead" }, g);
        n("text", { x: from + (side ? 10 : -10), y: at + (side ? 6 : 2), "text-anchor": "middle", "class": "pin-name" }, g).textContent = "ab"[side];
        if (p.nets[side]) {
          var x = LEFT + (p.nets[side] - 0.5) * RAIL;
          n("path", { d: "M" + from + " " + at + " H" + x, "class": "lead" }, g);
          n("circle", { cx: x, cy: at, r: 4, "class": "dot" }, g);
        }
      });
    });
    return box;
  }

  function words(b) {
    var nets = [];
    for (var i = 1; i <= b.nets; i++) {
      var screws = [];
      b.parts.forEach(function (p) { p.nets.forEach(function (net, side) { if (net === i) screws.push(p.tag + "ab"[side]); }); });
      nets.push("Net " + i + ": " + screws.join(", "));
    }
    return nets;
  }

  function draw(holder, view, api) {
    var b = view.board, n = window.NoyvjBench.node, marks = b.marks || {};
    if (levelKey !== view.level.id) { levelKey = view.level.id; first = null; }
    holder.className = "beside";
    var W = b.w * S, H = b.h * S, at = {};
    b.pins.forEach(function (p) { at[p.id] = { x: p.c * S + S / 2, y: p.r * S + S / 2, label: p.label, ends: p.ends }; });
    var stage = api.el("div", "board-face");
    stage.style.maxWidth = W * 1.15 + "px";
    stage.style.setProperty("--ratio", (W / H).toFixed(3));
    var root = n("svg", { viewBox: "0 0 " + W + " " + H, "class": "bench-svg", "aria-hidden": "true", focusable: "false" }, stage);
    b.parts.forEach(function (p) {
      var a = at[p.pins[0]], z = at[p.pins[1]];
      n("rect", { x: Math.min(a.x, z.x) - 27, y: Math.min(a.y, z.y) - 27, width: Math.abs(a.x - z.x) + 54, height: Math.abs(a.y - z.y) + 54, rx: 12, "class": "body " + p.type }, root);
      var g = n("g", { "class": "label" }, root), mx = (a.x + z.x) / 2, my = (a.y + z.y) / 2;
      symbol(n, g, p.type, mx, my);
    });
    function wirePath(pair, cls) {
      var a = at[pair[0]], z = at[pair[1]];
      var same = a.x === z.x || a.y === z.y, far = Math.abs(a.x - z.x) + Math.abs(a.y - z.y) > S;
      /* a long straight wire bows a little so it can be told from the screws it passes */
      var bow = same && far ? 12 : 0;
      var d = "M" + a.x + " " + a.y + " Q" + ((a.x + z.x) / 2 + (a.x === z.x ? bow : 0)) + " " + ((a.y + z.y) / 2 + (a.y === z.y ? bow : 0)) + " " + z.x + " " + z.y;
      n("path", { d: d, "class": cls }, root);
    }
    b.wires.forEach(function (w) { wirePath(w, "wire" + (marks.cut && marks.cut.join() === w.join() ? " cut-mark" : "")); });
    if (marks.wire) wirePath(marks.wire, "wire plan");

    function choose(pin) {
      if (first === null) { first = pin; api.redraw(); return; }
      var a = first, z = pin;
      first = null;
      if (a === z) { api.redraw(); return; }
      var joined = b.wires.some(function (w) { return (w[0] === a && w[1] === z) || (w[0] === z && w[1] === a); });
      api.move({ do: joined ? "cut" : "wire", a: a, b: z });
      api.redraw();
    }
    b.pins.forEach(function (p) {
      var button = api.el("button", "screw" + (marks.wire && marks.wire.indexOf(p.id) !== -1 ? " mark" : ""), p.label);
      button.type = "button";
      button.dataset.key = "screw-" + p.id;
      button.dataset.pin = p.id;
      button.style.left = (at[p.id].x / W * 100) + "%";
      button.style.top = (at[p.id].y / H * 100) + "%";
      button.setAttribute("aria-pressed", String(first === p.id));
      button.setAttribute("aria-label", "Screw " + p.label + ", " + p.ends + " wire" + (p.ends === 1 ? "" : "s"));
      button.addEventListener("click", function () { choose(p.id); });
      stage.appendChild(button);
    });
    holder.appendChild(stage);
    holder.appendChild(api.el("p", "note", (first ? "From " + at[first].label + ": tap another screw. " : "Tap a screw, then another. ") + "Wire used: " + b.length + "."));

    var side = api.el("div", "tray diagram");
    side.appendChild(api.el("h3", null, "Schematic"));
    side.appendChild(schematic(api, b));
    var details = api.el("details", "net-words");
    details.appendChild(api.el("summary", null, "The schematic in words"));
    words(b).forEach(function (line) { details.appendChild(api.el("p", "note", line)); });
    side.appendChild(details);
    side.appendChild(api.el("h3", null, "Wires on the board"));
    var list = api.el("div", "chips");
    b.wires.forEach(function (w) {
      var cut = api.el("button", marks.cut && marks.cut.join() === w.join() ? "suggested" : "", "✂ " + at[w[0]].label + " – " + at[w[1]].label);
      cut.type = "button";
      cut.dataset.key = "cut-" + w.join("-");
      cut.setAttribute("aria-label", "Cut the wire from " + at[w[0]].label + " to " + at[w[1]].label);
      cut.addEventListener("click", function () { first = null; api.move({ do: "cut", a: w[0], b: w[1] }); });
      list.appendChild(cut);
    });
    if (!b.wires.length) list.appendChild(api.el("p", "note", "No wires yet."));
    side.appendChild(list);
    holder.appendChild(side);
  }

  window.NoyvjBench.start({
    slug: "bench-wiring",
    modules: ["wiring.py", "levels.py", "rules.py"],
    words: { done: "Wired as drawn.", locked: "Still tangled" },
    draw: draw,
    tutorial: [
      { title: "A tangle", text: "Make the board match its schematic. Skip any time." },
      { selector: "#board", title: "Read the drawing", text: "Numbered rails are nets. Every screw joined to a rail must be joined together on the board, and to nothing else." },
      { selector: "#board", title: "Wire and cut", text: "Tap one screw then another to run a wire. Cut from the list of wires, or tap the same two again." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing. Clear brings the tangle back." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge names a wrong wire or counts the finished nets. Only when you ask." },
      { title: "Begin", text: "Start with the torch board. Your work is saved as you go." }
    ]
  });
})();
