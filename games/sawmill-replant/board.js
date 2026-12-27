/* Replanting Map: draws the clearing from above. Glue only: paths, crowding and post counts are the engine's answer (forest.py, rules.py). */
(function () {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";
  var WORDS = { open: "open ground", stump: "stump", tree: "old tree", rock: "rock", cabin: "the cabin", marker: "trail marker", post: "post stone" };

  function shape(tag, attrs, parent) {
    var n = document.createElementNS(NS, tag);
    Object.keys(attrs).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    parent.appendChild(n);
    return n;
  }

  function picture(cell) {
    var root = document.createElementNS(NS, "svg");
    root.setAttribute("viewBox", "0 0 32 32");
    root.setAttribute("aria-hidden", "true");
    root.setAttribute("class", "tile");
    if (cell.planted) {
      shape("path", { d: "M16 4 L24 17 H20 L26 25 H6 L12 17 H8 Z", "class": "sapling" }, root);
      shape("rect", { x: 14, y: 25, width: 4, height: 5, "class": "trunk" }, root);
      if (cell.crowded) shape("text", { x: 27, y: 12, "class": "flag" }, root).textContent = "!";
    } else if (cell.kind === "stump") {
      shape("ellipse", { cx: 16, cy: 19, rx: 10, ry: 7, "class": "stump" }, root);
      shape("ellipse", { cx: 16, cy: 17, rx: 6, ry: 3.5, "class": "stump-ring" }, root);
    } else if (cell.kind === "tree") {
      shape("path", { d: "M16 1 L27 16 H22 L30 27 H2 L10 16 H5 Z", "class": "old-tree" }, root);
    } else if (cell.kind === "rock") {
      shape("path", { d: "M5 26 L10 13 L19 9 L27 18 L28 26 Z", "class": "rock" }, root);
    } else if (cell.kind === "cabin") {
      shape("path", { d: "M3 15 L16 4 L29 15 H26 V29 H6 V15 Z", "class": "cabin" }, root);
      shape("rect", { x: 13, y: 19, width: 6, height: 10, "class": "lamp-door" }, root);
    } else if (cell.kind === "marker") {
      shape("rect", { x: 14, y: 6, width: 4, height: 24, "class": "trunk" }, root);
      shape("path", { d: "M18 6 L29 10.5 L18 15 Z", "class": "flag-cloth" }, root);
      if (cell.cut) shape("text", { x: 7, y: 16, "class": "flag" }, root).textContent = "✕";
    } else if (cell.kind === "post") {
      shape("path", { d: "M8 29 V11 Q16 2 24 11 V29 Z", "class": "stone" }, root);
      shape("text", { x: 16, y: 23, "class": "stone-count" }, root).textContent = String(cell.want);
    }
    if (cell.path && !cell.planted) shape("circle", { cx: 16, cy: 29, r: 2.5, "class": "path-dot" }, root);
    return root;
  }

  function words(cell, r, c) {
    var what = cell.planted ? "sapling" + (cell.crowded ? ", too close to another" : "") : WORDS[cell.kind];
    if (cell.kind === "post") what += " asking for " + cell.want + ", has " + cell.have;
    if (cell.cut) what += ", cut off";
    if (cell.path && !cell.planted) what += ", on an open path";
    return "Row " + (r + 1) + ", column " + (c + 1) + ", " + what;
  }

  function draw(holder, view, api) {
    var board = view.board;
    var marked = (board.marks && board.marks.cells) || [];
    var box = api.grid(holder, board.rows, board.cols, function (r, c) {
      var cell = board.cells[r][c];
      var mark = marked.some(function (s) { return s[0] === r && s[1] === c; });
      var met = cell.kind === "post" ? (cell.have === cell.want ? " met" : " unmet") : "";
      return { cls: "land " + cell.kind + met + (cell.planted ? " planted" : "") + (mark ? " mark" : ""), label: words(cell, r, c) + (mark ? ", suggested" : "") };
    }, function (r, c) { api.move({ do: "toggle", r: r, c: c }); }, "Clearing map");
    Array.prototype.forEach.call(box.children, function (b) { b.appendChild(picture(board.cells[+b.dataset.r][+b.dataset.c])); });
    holder.appendChild(api.el("p", "note", "Saplings " + board.count + " of at least " + board.need + ". Dots mark an open path from the cabin. " +
      "A stone's number counts the saplings around it; a green rim means it is met."));
  }

  window.NoyvjSawmill.start({
    slug: "sawmill-replant",
    modules: ["forest.py", "levels.py", "rules.py"],
    words: { done: "Replanted.", locked: "Not yet replanted" },
    draw: draw,
    tutorial: [
      { title: "Back to the stumps", text: "Plant saplings on the stumps without shutting the cabin in. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Plant and take up", text: "Tap a stump to plant, tap again to take it up. Saplings never stand side by side." },
      { selector: "#board", title: "Keep the paths", text: "The dots show the cabin's open paths to each trail flag. A cross means a flag is cut off." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one square, then the whole plan. Only when you ask." },
      { title: "Begin", text: "Start with the cabin yard. Your work is saved as you go." }
    ]
  });
})();
