/* Dry Furrows: draws the plot, the channels and the water in them. Glue only: every judgement is the engine's answer (rules.py, water.py). */
(function () {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";
  var ENDS = [[16, 0], [32, 16], [16, 32], [0, 16]];   // north, east, south, west

  function node(tag, attrs, parent) {
    var n = document.createElementNS(NS, tag);
    Object.keys(attrs).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    if (parent) parent.appendChild(n);
    return n;
  }
  function picture(cls) { return node("svg", { viewBox: "0 0 32 32", "aria-hidden": "true", focusable: "false", "class": cls }); }

  function channel(joins) {
    var root = picture("art channel-art");
    var d = joins.map(function (i) { return "M16 16 L" + ENDS[i][0] + " " + ENDS[i][1]; }).join(" ") + " M16 16 L16 16.1";
    node("path", { d: d, "class": "bank" }, root);
    node("path", { d: d, "class": "water" }, root);
    return root;
  }
  function bedArt(fed) {
    var root = picture("art bed-art");
    node("rect", { x: 4, y: 20, width: 24, height: 9, rx: 2, "class": "soil" }, root);
    [9, 16, 23].forEach(function (x) {
      node("path", { d: fed ? "M" + x + " 21 V9 M" + x + " 14 q-6 -1 -6 -7 q6 0 6 7 M" + x + " 12 q6 -1 6 -7 q-6 0 -6 7" : "M" + x + " 21 q1 -5 4 -6", "class": "sprout" }, root);
    });
    return root;
  }
  function springArt() {
    var root = picture("art spring-art");
    node("circle", { cx: 16, cy: 16, r: 11, "class": "pool" }, root);
    node("path", { d: "M8 16 q4 -4 8 0 t8 0 M10 22 q3 -3 6 0 t6 0", "class": "ripple" }, root);
    return root;
  }

  function draw(holder, view, api) {
    var board = view.board;
    var suggested = (board.marks && board.marks.cells) || [];
    holder.appendChild(api.el("p", "note", "Channel left: " + board.left + (board.terraced ? ". The corner number is the height: water never climbs." : ".")));
    var box = api.grid(holder, board.rows, board.cols, function (r, c) {
      var cell = board.cells[r][c];
      var mark = suggested.some(function (s) { return s[0] === r && s[1] === c; });
      var words = cell.kind === "rock" ? "rock" : cell.kind === "spring" ? "the spring"
        : cell.kind === "bed" ? "bed, " + (cell.watered ? "watered" : "dry")
          : cell.kind === "channel" ? "channel, " + (cell.wet ? "full of water" : "dry") : "bare ground";
      if (cell.height !== null && cell.kind !== "rock") words += ", height " + cell.height;
      return { cls: "soilcell " + cell.kind + (cell.wet ? " wet" : "") + (cell.watered ? " watered" : "") + (cell.height !== null ? " h" + cell.height : "") + (mark ? " mark" : ""),
        label: "Row " + (r + 1) + ", column " + (c + 1) + ", " + words + (mark ? ", suggested" : "") };
    }, function (r, c) { api.move({ do: "dig", r: r, c: c }); }, "The plot");
    Array.prototype.forEach.call(box.children, function (b) {
      var cell = board.cells[+b.dataset.r][+b.dataset.c];
      if (cell.kind === "channel") b.appendChild(channel(cell.joins));
      if (cell.kind === "spring") b.appendChild(springArt());
      if (cell.kind === "bed") { b.appendChild(bedArt(cell.watered)); if (cell.watered) b.appendChild(api.el("span", "tick-mark", "✓")); }
      if (cell.height !== null && cell.kind !== "rock") b.appendChild(api.el("span", "height-tag", String(cell.height)));
    });
  }

  window.NoyvjFarm.start({
    slug: "farm-water",
    modules: ["water.py", "levels.py", "rules.py"],
    words: { done: "Flowing.", locked: "Still dry" },
    draw: draw,
    tutorial: [
      { title: "Water the beds", text: "Dig channels from the spring until every bed has water beside it. Skip any time." },
      { selector: "#board", title: "Dig and fill", text: "Tap bare ground to dig, tap again to fill it in. A full square turns blue." },
      { selector: "#board", title: "Terraces", text: "On the hill plots each square has a height, and water only runs level or down." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge points at a square, then tells you what to do there. Only when you ask." },
      { title: "Begin", text: "Start with the flat plot. Your work is saved as you go." }
    ]
  });
})();
