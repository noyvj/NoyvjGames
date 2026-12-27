/* Mend the Tool: draws the tool's outline, the laid fragments and the bin, with every edge drawn as it is: a plain bar for a smooth side, one of four
 * shapes and its letter for a break. Glue only: whether a fragment fits is the engine's answer (rules.py). Which fragment is in hand and how it is
 * turned are the page's own choices and are not saved. */
(function () {
  "use strict";
  var PROFILE = {
    Z: "M2 3 L7 11 L12 3 L17 11 L22 3 L27 11 L32 3 L37 11 L42 3",
    S: "M2 3 H10 V10 H18 V3 H26 V10 H34 V3 H42",
    W: "M2 6 Q7 14 12 6 T22 6 T32 6 T42 6",
    N: "M2 3 H14 L22 13 L30 3 H42"
  };
  var NAMES = { Z: "saw-tooth", S: "step", W: "wave", N: "notch" };
  var SIDE = ["top", "right", "bottom", "left"];
  var hand = null, turns = {}, levelSeen = "", markSeen = "";

  function edges(api, parent, sides, x, y) {
    var g = api.svg("g", { transform: "translate(" + x + " " + y + ")" }, parent);
    sides.forEach(function (kind, d) {
      if (kind === null) return;
      var turn = api.svg("g", { transform: "rotate(" + d * 90 + " 22 22)" }, g);
      api.svg("path", { d: kind ? PROFILE[kind] : "M1 2 H43", "class": kind ? "break-line" : "smooth-line" }, turn);
      if (kind) {
        var at = [[22, 22], [33, 26], [22, 30], [11, 26]][d];
        api.svg("text", { x: at[0], y: at[1], "class": "break-letter" }, g).textContent = kind;
      }
    });
  }

  function sideWords(sides) {
    return sides.map(function (k, d) { return k === null ? "" : k ? SIDE[d] + " " + NAMES[k] + " break" : SIDE[d] + " smooth"; }).filter(Boolean).join(", ");
  }

  function fragment(api, look) {
    var rows = 1 + Math.max.apply(null, look.map(function (c) { return c.r; }));
    var cols = 1 + Math.max.apply(null, look.map(function (c) { return c.c; }));
    var s = api.svg("svg", { viewBox: "-2 -2 " + (cols * 44 + 4) + " " + (rows * 44 + 4), "class": "frag-art", "aria-hidden": "true", focusable: "false" });
    s.style.width = (cols * 1.9) + "rem";
    look.forEach(function (c) {
      api.svg("rect", { x: c.c * 44, y: c.r * 44, width: 44, height: 44, "class": "frag-fill" }, s);
      edges(api, s, c.sides, c.c * 44, c.r * 44);
    });
    return s;
  }

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {};
    if (view.level.id !== levelSeen) { levelSeen = view.level.id; hand = null; turns = {}; markSeen = ""; }
    var mark = marks.cells ? view.level.id + ":" + marks.piece + ":" + marks.turn : "";
    if (mark && mark !== markSeen) { hand = marks.piece; turns[hand] = marks.turn; }
    markSeen = mark;
    if (hand === null || hand >= board.pieces.length || board.pieces[hand].placed) {
      hand = null;
      for (var i = 0; i < board.pieces.length; i++) { if (!board.pieces[i].placed) { hand = i; break; } }
    }
    holder.classList.add("beside");
    var marked = {};
    (marks.cells || []).forEach(function (p) { marked[p[0] + "," + p[1]] = true; });

    var grid = api.grid(holder, board.rows, board.cols, function (r, c) {
      var cell = board.cells[r][c], where = "Row " + (r + 1) + ", column " + (c + 1) + ": ";
      if (!cell.tool) return { cls: "outside", label: where + "not part of the tool", disabled: true };
      var laid = cell.piece !== null;
      return { cls: "tool" + (laid ? " laid laid" + (cell.piece % 4) : "") + (marked[r + "," + c] ? " mark" : "") +
        (laid && marks.piece === cell.piece && !marks.cells ? " mark" : ""),
        label: where + (laid ? "fragment " + (cell.piece + 1) + ", " + sideWords(cell.sides) + ". Tap to lift." : "bare") };
    }, function (r, c) {
      var cell = board.cells[r][c];
      if (cell.piece !== null) { hand = cell.piece; api.move({ do: "lift", piece: cell.piece }); return; }
      if (hand === null) { api.toast("Every fragment is laid."); return; }
      api.move({ do: "place", piece: hand, turn: turns[hand] || 0, r: r, c: c });
    }, "The tool");
    board.cells.forEach(function (row, r) {
      row.forEach(function (cell, c) {
        if (!cell.tool) return;
        var s = api.svg("svg", { viewBox: "0 0 44 44", "class": "cell-art", "aria-hidden": "true", focusable: "false" }, grid.children[r * board.cols + c]);
        edges(api, s, cell.sides, 0, 0);
        if (cell.piece !== null) api.svg("text", { x: 22, y: 22, "class": "frag-number small" }, s).textContent = cell.piece + 1;
      });
    });

    var buttons = api.el("div", "board-buttons");
    var turn = api.el("button", null, "\u21bb Turn fragment " + (hand === null ? "" : hand + 1) + " (T)");
    turn.type = "button";
    turn.id = "turn-fragment";
    turn.dataset.key = "turn";
    turn.disabled = hand === null;
    turn.addEventListener("click", function () { turns[hand] = ((turns[hand] || 0) + 1) % 4; api.redraw(); });
    buttons.appendChild(turn);
    holder.appendChild(buttons);

    var tray = api.el("div", "tray");
    tray.setAttribute("role", "group");
    tray.setAttribute("aria-label", "Fragments in the bin");
    board.pieces.forEach(function (piece, i) {
      var look = piece.looks[turns[i] || 0];
      var b = api.el("button", "frag" + (piece.placed ? " used" : ""));
      b.type = "button";
      b.dataset.key = "frag-" + i;
      b.dataset.piece = i;
      b.disabled = piece.placed;
      b.setAttribute("aria-pressed", String(i === hand));
      b.setAttribute("aria-label", "Fragment " + (i + 1) + (piece.placed ? ", laid" : ": " + look.map(function (c) {
        return "square " + (c.r + 1) + "," + (c.c + 1) + " " + sideWords(c.sides); }).join("; ")));
      b.appendChild(fragment(api, look));
      b.appendChild(api.el("span", "frag-state", (i + 1) + (piece.placed ? ": laid" : i === hand ? ": in hand" : ": in the bin")));
      b.addEventListener("click", function () { hand = i; api.redraw(); });
      tray.appendChild(b);
    });
    holder.appendChild(tray);
    holder.appendChild(api.el("p", "note", "Plain bar: a smooth outside edge. Z saw-tooth, S step, W wave, N notch: a break, which must meet the same letter."));
  }

  window.NoyvjSmithy.start({
    slug: "smithy-repair",
    modules: ["levels.py", "rules.py"],
    words: { done: "Mended:", locked: "Still broken" },
    draw: draw,
    key: function (event) {
      var button = document.getElementById("turn-fragment");
      if (event.key.toLowerCase() !== "t" || !button || button.disabled) return false;
      button.click();
      return true;
    },
    tutorial: [
      { title: "Mend the tool", text: "Lay the fragments so every break meets its own other half. Skip any time." },
      { selector: "#board", title: "Outline and fragments", text: "Choose a fragment, turn it, then tap a square it should cover. Tap a laid fragment to lift it." },
      { selector: "#undo-button", title: "Free to change", text: "Undo takes back one step. Clear empties the outline." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one fragment, then the whole mend. Only when you ask." },
      { title: "Begin", text: "Start with the claw hammer. Your work is saved as you go." }
    ]
  });
})();
