/* Shoring: draws the tunnel map, its props and the cracked spans. Glue only: every judgement is the engine's answer (rules.py, spans.py). */
(function () {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";

  function icon(path, cls) {
    var root = document.createElementNS(NS, "svg");
    root.setAttribute("viewBox", "0 0 32 32");
    root.setAttribute("aria-hidden", "true");
    root.setAttribute("class", cls);
    var p = document.createElementNS(NS, "path");
    p.setAttribute("d", path);
    root.appendChild(p);
    return root;
  }

  function draw(holder, view, api) {
    var board = view.board;
    var suggested = (board.marks && board.marks.cells) || [];
    var box = api.grid(holder, board.rows, board.cols, function (r, c) {
      var cell = board.cells[r][c];
      var mark = suggested.some(function (s) { return s[0] === r && s[1] === c; });
      var words = cell.kind === "rock" ? "rock" : (cell.kind === "rail" ? "rails" : "tunnel") + (cell.prop ? " with a prop" : "") + (cell.long ? ", in a span that is too long" : "");
      return { text: cell.long ? "!" : "", cls: "shaft " + cell.kind + (cell.prop ? " prop" : "") + (cell.long ? " long" : "") + (mark ? " mark" : ""),
        label: "Row " + (r + 1) + ", column " + (c + 1) + ", " + words + (mark ? ", suggested" : "") };
    }, function (r, c) { api.move({ do: "prop", r: r, c: c }); }, "Tunnel map");
    Array.prototype.forEach.call(box.children, function (b) {
      if (b.classList.contains("rail")) b.appendChild(icon("M9 0 V32 M23 0 V32 M5 6 H27 M5 16 H27 M5 26 H27", "rail-icon"));
      if (b.classList.contains("prop")) b.appendChild(icon("M4 5 H28 V11 H4 Z M12 11 H20 V28 H12 Z M7 28 H25 V31 H7 Z", "prop-icon"));
    });
  }

  window.NoyvjMine.start({
    slug: "mine-shoring",
    modules: ["spans.py", "levels.py", "rules.py"],
    words: { done: "Shored.", locked: "Still sagging" },
    draw: draw,
    tutorial: [
      { title: "Mind the roof", text: "Stand props until no straight run of tunnel is longer than the gallery allows. Skip any time." },
      { selector: "#board", title: "Spans", text: "A cracked square with ! is part of a span that is too long, across or down." },
      { selector: "#board", title: "Props", text: "Tap a tunnel square to stand a prop, tap again to take it back. Rails take no prop." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge points at a span, then names a square. Only when you ask." },
      { title: "Begin", text: "Start at the north heading. Your work is saved as you go." }
    ]
  });
})();
