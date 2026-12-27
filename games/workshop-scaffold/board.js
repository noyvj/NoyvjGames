/* Scaffold Climb: draws the house front, the scaffold built so far and the pile. Glue only: which pieces fit is the engine's answer. */
(function () {
  "use strict";
  var SIGN = { ladder: "≡", plank: "═", up: "╱" };

  function draw(holder, view, api) {
    var board = view.board, site = board.site;
    var built = {}, reach = {}, marked = board.marks && board.marks.cell;
    board.scaffold.forEach(function (s) { built[s.r + "," + s.c] = s; });
    board.moves.forEach(function (m) { reach[m.end[0] + "," + m.end[1]] = m; });
    api.grid(holder, site.length, site[0].length, function (r, c) {
      var ch = site[r][c], key = r + "," + c, piece = built[key], move = reach[key];
      var cls = "sky", text = "", words = "open air";
      if (ch === "#") { cls = "stone-wall"; words = "wall"; }
      if (ch === "o") { text = "✦"; cls = "lantern"; words = "lantern"; }
      if (ch === "G") { text = "⌂"; cls = "gap"; words = "the roof gap"; }
      if (ch === "S") { text = "▲"; cls = "foot"; words = "the foot of the scaffold"; }
      if (piece) {
        cls = "built " + piece.kind + (ch === "o" ? " lit" : "") + (ch === "G" ? " gap" : "");
        text = ch === "o" ? "✦" : ch === "G" ? "⌂" : piece.kind === "brace" ? (piece.dir === "left" ? "╲" : "╱") : SIGN[piece.kind];
        words = piece.kind + ", piece " + piece.step + (ch === "o" ? ", lantern passed" : "") + (ch === "G" ? ", on the roof gap" : "");
      }
      if (board.end[0] === r && board.end[1] === c) { cls += " tip"; words += ", top of the scaffold"; }
      var mark = marked && marked[0] === r && marked[1] === c;
      if (move) { cls += " can" + (mark ? " mark" : ""); if (!text) text = "+"; words += ". Add a " + move.name + " to here" + (mark ? ", suggested" : ""); }
      return { text: text, cls: cls, label: "Row " + (site.length - r) + " from the ground, column " + (c + 1) + ": " + words };
    }, function (r, c) {
      var move = reach[r + "," + c];
      if (move) api.move({ do: "add", piece: move.piece, dir: move.dir });
      else if (board.end[0] === r && board.end[1] === c && board.scaffold.length) api.move({ do: "back" });
    }, "House front");

    var pile = api.el("div", "tray");
    pile.setAttribute("role", "group");
    pile.setAttribute("aria-label", "Pieces in the pile");
    board.pile.forEach(function (p) {
      var chip = api.el("span", "pile-chip" + (p.left ? "" : " used"), p.name + (p.id === "S" ? "" : " " + p.length) + " × " + p.left);
      pile.appendChild(chip);
    });
    holder.appendChild(pile);
    var back = api.el("button", null, "Take back the last piece (Backspace)");
    back.type = "button";
    back.dataset.key = "back";
    back.disabled = !board.scaffold.length;
    back.addEventListener("click", function () { api.move({ do: "back" }); });
    holder.appendChild(back);
    var list = api.el("div", "tray moves");
    list.setAttribute("role", "group");
    list.setAttribute("aria-label", "Pieces that fit next");
    board.moves.forEach(function (m) {
      var b = api.el("button", null, "+ " + m.name);
      b.type = "button";
      b.dataset.key = "add-" + m.piece + "-" + m.dir;
      b.addEventListener("click", function () { api.move({ do: "add", piece: m.piece, dir: m.dir }); });
      list.appendChild(b);
    });
    holder.appendChild(list);
  }

  window.NoyvjWorkshop.start({
    slug: "workshop-scaffold",
    modules: ["climbing.py", "levels.py", "rules.py"],
    draw: draw,
    key: function (event, api) { if (event.key === "Backspace") { api.move({ do: "back" }); return true; } return false; },
    tutorial: [
      { title: "A hole in the roof", text: "Build a way up to the gap with the pieces in the pile. Nothing is timed and nobody falls. Skip any time." },
      { selector: "#board", title: "Tap where it should reach", text: "Squares marked with a plus can be reached next. Tap one to add that piece, or use the buttons under the pile." },
      { selector: "#board", title: "Rules of the scaffold", text: "A plank cannot follow a plank. Pass every lantern, and finish exactly on the gap. Tap the top square to take a piece back." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one piece, then the whole way up. Only when you ask." },
      { title: "Begin", text: "Start with the shed. Your work is saved as you go." }
    ]
  });
})();
