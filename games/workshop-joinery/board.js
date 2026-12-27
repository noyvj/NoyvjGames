/* Workshop Joinery: draws the frame and the timber rack. Glue only: which pieces fit where is the engine's answer (rules.py). */
(function () {
  "use strict";
  var chosen = null, turns = {}, lastLevel = null;

  function rackButton(piece, api, view) {
    var b = api.el("button", piece.placed ? "used" : "");
    b.type = "button";
    b.dataset.key = "piece-" + piece.id;
    b.dataset.piece = piece.id;
    var shape = piece.shapes[turns[piece.id] || 0];
    var minC = Math.min.apply(null, shape.map(function (s) { return s[1]; }));
    var maxC = Math.max.apply(null, shape.map(function (s) { return s[1]; }));
    var maxR = Math.max.apply(null, shape.map(function (s) { return s[0]; }));
    var mini = api.el("span", "mini");
    mini.setAttribute("aria-hidden", "true");
    mini.style.gridTemplateColumns = "repeat(" + (maxC - minC + 1) + ", 0.65rem)";
    for (var r = 0; r <= maxR; r++) {
      for (var c = minC; c <= maxC; c++) {
        var filled = shape.some(function (s) { return s[0] === r && s[1] === c; });
        var dot = api.el("span", filled ? "wood wood" + piece.tone : "");
        if (r === 0 && c === 0) dot.style.outline = "2px dotted var(--ws-text)";
        mini.appendChild(dot);
      }
    }
    b.appendChild(mini);
    b.appendChild(api.el("span", null, piece.id + " · " + piece.timber + (piece.placed ? " (in)" : "")));
    b.setAttribute("aria-pressed", String(chosen === piece.id));
    b.setAttribute("aria-label", "Piece " + piece.id + ", " + piece.timber + ", " + shape.length + " squares, " +
      (maxR + 1) + " tall and " + (maxC - minC + 1) + " wide" + (piece.placed ? ", in the frame" : ""));
    b.addEventListener("click", function () { chosen = chosen === piece.id ? null : piece.id; api.redraw(); });
    return b;
  }

  function turn(api) {
    if (!chosen) { api.announce("Choose a piece first."); return; }
    turns[chosen] = ((turns[chosen] || 0) + 1) % 4;
    api.redraw();
    api.announce("Piece " + chosen + " turned.");
  }

  function press(board, api, r, c) {
    var here = board.cells[r][c].piece;
    if (here) {                                   // lift it and keep it in hand, turned as it was
      chosen = here;
      api.move({ do: "lift", piece: here });
      return;
    }
    if (!chosen) { api.toast("Choose a timber piece from the rack first."); api.announce("Choose a piece first."); return; }
    var was = chosen;
    var reply = api.move({ do: "place", piece: was, turns: turns[was] || 0, r: r, c: c });
    if (reply && reply.ok) { chosen = null; api.redraw(); }
  }

  function draw(holder, view, api) {
    var board = view.board;
    if (view.level.id !== lastLevel) { lastLevel = view.level.id; chosen = null; turns = {}; }
    // a piece in the frame knows its own turn (after a reload, undo or the shown answer), so lifting it keeps that turn
    view.board.pieces.forEach(function (p) { if (p.placed) turns[p.id] = p.turn; });
    var marked = (board.marks && board.marks.cells) || [];
    var tone = {};
    board.pieces.forEach(function (p) { tone[p.id] = p.tone; });
    api.grid(holder, board.rows, board.cols, function (r, c) {
      var cell = board.cells[r][c];
      if (!cell) return { cls: "outside", disabled: true, label: "Outside the frame" };
      var mark = marked.some(function (s) { return s[0] === r && s[1] === c; });
      var words = cell.piece ? "piece " + cell.piece : "open";
      return {
        text: cell.piece, cls: (cell.piece ? "wood wood" + tone[cell.piece] : "") + (mark ? " mark" : ""),
        label: "Row " + (r + 1) + ", column " + (c + 1) + ", " + words + (mark ? ", suggested" : "")
      };
    }, function (r, c) { press(board, api, r, c); }, "Frame");
    var tray = api.el("div", "tray");
    tray.setAttribute("role", "group");
    tray.setAttribute("aria-label", "Timber rack");
    board.pieces.forEach(function (p) { tray.appendChild(rackButton(p, api, view)); });
    var turnButton = api.el("button", null, "Turn piece (R)");
    turnButton.type = "button";
    turnButton.id = "turn-button";
    turnButton.dataset.key = "turn";
    turnButton.addEventListener("click", function () { turn(api); });
    tray.appendChild(turnButton);
    holder.appendChild(tray);
  }

  window.NoyvjWorkshop.start({
    slug: "workshop-joinery",
    modules: ["solver.py", "levels.py", "rules.py"],
    draw: draw,
    key: function (event, api) { if (event.key.toLowerCase() === "r") { turn(api); return true; } return false; },
    tutorial: [
      { title: "The builder's frames", text: "A frame is chalked on the floor. Fill it with the timber on the rack and the workshop learns a new kind of building. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Choose and place", text: "Pick a piece from the rack, then tap the square where its dotted corner should go. Tap a placed piece to lift it." },
      { selector: "#board", title: "Turning", text: "Press Turn piece, or R, to turn the chosen piece a quarter. Pieces never flip." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then a marked place, then the whole answer. Only when you ask." },
      { title: "Begin", text: "Start with the shed door. Your work is saved as you go." }
    ]
  });
})();
