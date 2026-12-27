/* Rising Air: draws the turned mould as a grid of sand and casting. Glue only: where a hole may go and where air is trapped is the engine's answer
 * (rules.py). Every mark is a letter or a sign, so nothing is told by colour alone. */
(function () {
  "use strict";

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {};
    holder.classList.add("beside");
    var rules = ["Air rises or slides, never sinks."];
    if (board.drop !== null) rules.push("The metal may fall at most " + board.drop + " square" + (board.drop === 1 ? "" : "s") + " straight down from the pour hole.");
    if (board.faces) rules.push("\u2715 is a show face: no hole there.");
    if (board.feed) rules.push("Every 2 by 2 lump needs a hole straight above it.");
    holder.appendChild(api.el("p", "note", rules.join(" ")));

    var turn = api.el("div", "mould-buttons");
    var t = api.el("button", marks.turn ? "mark" : "", "\u21bb Turn (T)");
    t.type = "button";
    t.id = "turn-mould";
    t.dataset.key = "turn";
    t.addEventListener("click", function () { api.move({ do: "turn" }); });
    var cast = api.el("button", "primary", "Cast (P)");
    cast.type = "button";
    cast.id = "cast-mould";
    cast.dataset.key = "cast";
    cast.addEventListener("click", function () { api.move({ do: "cast" }); });
    turn.appendChild(t);
    turn.appendChild(cast);
    holder.appendChild(turn);

    api.grid(holder, board.rows, board.cols, function (r, c) {
      var cell = board.cells[r][c], marked = marks.cell && marks.cell[0] === r && marks.cell[1] === c;
      var where = "Row " + (r + 1) + ", square " + (c + 1) + ": ";
      if (!cell.metal) return { cls: "sand", label: where + "sand", disabled: true };
      var text = cell.hole === "pour" ? "P" : cell.hole === "vent" ? "V" : cell.gap ? "gap" : cell.lump ? "!" : cell.face ? "\u2715" : "";
      var label = where + "casting" + (cell.hole ? ", " + cell.hole + " hole" : "") + (cell.gap ? ", trapped air" : "") +
        (cell.lump ? ", shrunken lump" : "") + (cell.face ? ", show face" : "") + (cell.drill && !cell.hole ? ", open to a drill" : "");
      var cls = "metal" + (cell.drill ? " drill" : "") + (cell.hole ? " hole" : "") + (cell.gap ? " gap" : "") + (cell.lump ? " lump" : "") +
        (board.cast && !cell.gap ? " full" : "") + (marked ? " mark" : "");
      return { text: text, label: label, cls: cls };
    }, function (r, c) { api.move({ do: "drill", r: r, c: c }); }, "The mould, sand and casting");
    holder.appendChild(api.el("p", "note", "A thick dashed top edge marks a square a drill can reach. P is the pour hole, V a vent."));
  }

  window.NoyvjSmithy.start({
    slug: "smithy-mould",
    modules: ["levels.py", "rules.py"],
    words: { done: "Cast:", locked: "Still in the sand" },
    draw: draw,
    key: function (event) {
      var id = { t: "turn-mould", p: "cast-mould" }[event.key.toLowerCase()];
      if (!id || !document.getElementById(id)) return false;
      document.getElementById(id).click();
      return true;
    },
    tutorial: [
      { title: "Let the air out", text: "Metal goes in one hole; air must get out, rising or sliding, never sinking. Skip any time." },
      { selector: "#board", title: "The mould", text: "Turn it, drill the pour hole and vents from above, then cast. Gaps show where air was caught." },
      { selector: "#undo-button", title: "Free to change", text: "Undo takes back a step. Clear starts the mould again." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then the next step, then the whole plan. Only when you ask." },
      { title: "Begin", text: "Start with the thorn hook. Your work is saved as you go." }
    ]
  });
})();
