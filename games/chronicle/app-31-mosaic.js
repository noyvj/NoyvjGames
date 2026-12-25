/* Chronicle, extra part 31: the world mosaic. One tile for every puzzle solved, in any set. Simple coloured shapes only,
 * drawn in code: no borders and no country names. Browser glue only. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, el = A.el, clear = A.clear, panel = A.panel;

  // a very coarse world, one letter for each tile of land
  var LAND = [
    "........................",
    ".####..##.....########..",
    "######.#...##.#########.",
    "..###......##########...",
    "..##......####.#####....",
    "...##.....#####..#.#....",
    "....###...#####.....#...",
    "....####...###......##..",
    "....###....##......####.",
    ".....##....#.......#.##.",
    ".....#..................",
  ];
  var COLOURS = [["#e8c46a", "#d0a94c"], ["#7fae78", "#669661"], ["#c9744c", "#b06038"], ["#7fc3d0", "#63a9b8"], ["#a58fc4", "#8c74ad"]];

  var TILES = [];
  LAND.forEach(function (row, y) {
    for (var x = 0; x < row.length; x++) if (row[x] === "#") TILES.push({ x: x, y: y });
  });
  // the order the tiles arrive in: scattered, and always the same
  var ORDER = TILES.map(function (_t, i) { return i; }).sort(function (a, b) {
    return ((a * 53 + 17) % 251) - ((b * 53 + 17) % 251) || a - b;
  });

  function art(filled) {
    var on = {}, body = "";
    ORDER.slice(0, filled).forEach(function (i) { on[i] = true; });
    TILES.forEach(function (t, i) {
      var x = t.x * 10, y = t.y * 10, pair = COLOURS[(t.x * 3 + t.y * 5) % COLOURS.length];
      if (!on[i]) { body += '<rect x="' + (x + 1) + '" y="' + (y + 1) + '" width="8" height="8" class="mosaic-empty"/>'; return; }
      body += '<polygon points="' + x + "," + y + " " + (x + 10) + "," + y + " " + x + "," + (y + 10) + '" fill="' + pair[0] + '"/>' +
        '<polygon points="' + (x + 10) + "," + y + " " + (x + 10) + "," + (y + 10) + " " + x + "," + (y + 10) + '" fill="' + pair[1] + '"/>';
    });
    var n = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    n.setAttribute("viewBox", "0 0 240 110");
    n.setAttribute("class", "mosaic-art");
    n.setAttribute("role", "img");
    n.setAttribute("aria-label", "A world mosaic with " + filled + " of " + TILES.length + " tiles laid");
    n.innerHTML = body;
    return n;
  }

  panel("mosaic-toggle-button", "mosaic-panel", function () {
    var solved = A.view.solves, filled = Math.min(solved, TILES.length), box = clear($("mosaic-body"));
    box.appendChild(el("p", "checklist-total", "Tiles laid: " + filled + " of " + TILES.length + "."));
    box.appendChild(art(filled));
    box.appendChild(el("p", "note", filled === TILES.length ? "The picture is whole. Puzzles solved: " + solved + "." : "Every puzzle you solve, in any set, lays one more."));
  });
})();
