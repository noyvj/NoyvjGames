/* Rivet Hold: draws the wall, the plates and a button on every hole. Glue only: which plates still move is the engine's answer (rules.py). Plates are
 * told apart by letter and line style, and every hole is labelled with what it goes through, so nothing rests on colour. */
(function () {
  "use strict";
  var DASH = ["", "12 6", "3 6", "16 5 3 5", "8 3", "1 8"];

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {}, unit = 100;
    function labelSpot(r) {       // a square of the plate with no hole on it, so the letter is not covered
      for (var y = r[3]; y >= r[1]; y--) {
        for (var x = r[0]; x <= r[2]; x++) {
          if (!board.holes.some(function (h) { return h.x === x && h.y === y; })) return [x, y];
        }
      }
      return [r[2], r[3]];
    }
    var frame = api.el("div", "frame");
    frame.style.setProperty("--cols", board.cols);
    frame.style.setProperty("--rows", board.rows);
    var s = api.svg("svg", { viewBox: "0 0 " + board.cols * unit + " " + board.rows * unit, "aria-hidden": "true", focusable: "false" }, frame);
    board.walls.forEach(function (w) {
      var x = w[0] * unit + 4, y = w[1] * unit + 4, width = (w[2] - w[0] + 1) * unit - 8, height = (w[3] - w[1] + 1) * unit - 8;
      api.svg("rect", { x: x, y: y, width: width, height: height, "class": "wall-art" }, s);
      for (var i = 20; i < width + height; i += 34) {
        api.svg("path", { d: "M" + (x + Math.max(0, i - height)) + " " + (y + Math.min(i, height)) + " L" + (x + Math.min(i, width)) + " " + (y + Math.max(0, i - width)), "class": "wall-hatch" }, s);
      }
      api.svg("text", { x: x + 6, y: y + 30, "class": "plate-letter" }, s).textContent = "#";
    });
    board.plates.forEach(function (p, i) {
      var inset = 8 + i * 4, r = p.rect;
      api.svg("rect", { x: r[0] * unit + inset, y: r[1] * unit + inset, width: (r[2] - r[0] + 1) * unit - 2 * inset, height: (r[3] - r[1] + 1) * unit - 2 * inset,
        rx: 14, "class": "plate-art plate" + i + (p.held ? " held" : ""), "stroke-dasharray": DASH[i % DASH.length] }, s);
    });
    board.plates.forEach(function (p) {
      var at = labelSpot(p.rect);
      api.svg("text", { x: at[0] * unit + 50, y: at[1] * unit + 62, "text-anchor": "middle", "class": "plate-letter" }, s)
        .textContent = p.name + (p.held ? "\u2713" : "");
    });
    board.holes.forEach(function (h, i) {
      var b = api.el("button", "hole" + (h.set ? " set" : "") + (marks.hole === i ? " mark" : ""));
      b.appendChild(api.el("span", "head", h.joins));
      b.type = "button";
      b.dataset.key = "hole-" + i;
      b.dataset.hole = i;
      b.style.left = (100 * (h.x + 0.5) / board.cols) + "%";
      b.style.top = (100 * (h.y + 0.5) / board.rows) + "%";
      b.setAttribute("aria-pressed", String(h.set));
      b.setAttribute("aria-label", "Hole at column " + (h.x + 1) + ", row " + (h.y + 1) + ", through " +
        h.joins.split("").map(function (c) { return c === "#" ? "the wall" : "plate " + c; }).join(" and ") + (h.set ? ", riveted" : ""));
      b.addEventListener("click", function () { api.move({ do: "rivet", hole: i }); });
      frame.appendChild(b);
    });
    holder.appendChild(frame);
    holder.appendChild(api.el("p", "note", "# is the anvil wall. A filled round head is a rivet; an open one is an empty hole."));
  }

  window.NoyvjSmithy.start({
    slug: "smithy-rivets",
    modules: ["levels.py", "rules.py"],
    words: { done: "Riveted:", locked: "Still loose" },
    draw: draw,
    tutorial: [
      { title: "Hold it fast", text: "Rivet the loose plates so nothing can swing or slide. Skip any time." },
      { selector: "#board", title: "Plates and holes", text: "Tap a hole to set a rivet. Its letters say which pieces it goes through; # is the wall." },
      { selector: "#undo-button", title: "Free to change", text: "Undo takes back one rivet. Clear knocks them all out." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one rivet, then the whole pattern. Only when you ask." },
      { title: "Begin", text: "Start with the shelf bracket. Your work is saved as you go." }
    ]
  });
})();
