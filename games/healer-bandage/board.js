/* Neat Wrap: draws the shape to cover and the bandage over it. Glue only: the rules and the search are the engine's answer (wrap.py). */
(function () {
  "use strict";

  function words(board, square) {
    var out = [];
    if (square === board.start) out.push("the pin");
    if (square === board.end) out.push("the tuck square");
    if (board.straight.indexOf(square) !== -1) out.push("a splint, cross straight");
    if (board.turn.indexOf(square) !== -1) out.push("a joint, turn here");
    var knot = board.knots.indexOf(square);
    if (knot !== -1) out.push("knot " + (knot + 1));
    return out;
  }

  function sign(board, square) {
    var knot = board.knots.indexOf(square);
    if (square === board.start) return "\u25c9";
    if (knot !== -1) return String(knot + 1);
    if (board.straight.indexOf(square) !== -1) return "=";
    if (board.turn.indexOf(square) !== -1) return "L";
    if (square === board.end) return "T";
    return "";
  }

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {};
    var wrapper = api.el("div", "wrap-board");
    wrapper.style.setProperty("--cols", board.cols);
    wrapper.style.setProperty("--rows", board.rows);
    holder.appendChild(wrapper);
    api.grid(wrapper, board.rows, board.cols, function (r, c) {
      var square = r * board.cols + c;
      if (board.cells.indexOf(square) === -1) return { cls: "outside", disabled: true, label: "Outside the shape" };
      var at = board.path.indexOf(square);
      var notes = words(board, square);
      return {
        key: "square", text: sign(board, square),
        cls: (at === -1 ? "bare" : "wrapped") + (at === board.path.length - 1 ? " head" : "") + (marks.cell === square ? " mark" : ""),
        label: "Row " + (r + 1) + ", column " + (c + 1) + ", " + (at === -1 ? "bare" : "wrapped, step " + (at + 1)) +
          (notes.length ? ", " + notes.join(", ") : "") + (at === board.path.length - 1 ? ", end of the bandage" : "") +
          (marks.cell === square ? ", suggested next" : "")
      };
    }, function (r, c) { api.move({ do: "tap", cell: r * board.cols + c }); }, "The shape to wrap");

    var overlay = api.svg("svg", { viewBox: "0 0 " + board.cols + " " + board.rows, preserveAspectRatio: "none", "aria-hidden": "true", focusable: "false", "class": "wrap-line" }, wrapper);
    var points = board.path.map(function (s) { return (s % board.cols + 0.5) + "," + (Math.floor(s / board.cols) + 0.5); }).join(" ");
    if (board.path.length > 1) {
      api.svg("polyline", { points: points, "class": "linen" }, overlay);
      api.svg("polyline", { points: points, "class": "stitch" }, overlay);
    }
    holder.appendChild(api.el("p", "note key-line", "\u25c9 pin, T tuck, = splint, L joint, numbers are knots. Turns so far: " + board.turns + "."));
    board.broken.forEach(function (why) { holder.appendChild(api.el("p", "broken", "\u2715 " + why.charAt(0).toUpperCase() + why.slice(1) + ".")); });
  }

  window.NoyvjHealer.start({
    slug: "healer-bandage",
    modules: ["wrap.py", "levels.py", "rules.py"],
    words: { done: "All better:", locked: "Still to mend" },
    draw: draw,
    key: function (event, api) {
      if (event.key !== "Backspace") return false;
      var path = api.view().board.path;
      if (path.length > 1) api.move({ do: "tap", cell: path[path.length - 2] });
      return true;
    },
    tutorial: [
      { title: "A scraped wing", text: "Cover every square of the shape with one bandage. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Wrap", text: "Tap a square next to the end of the bandage. Tap a wrapped square to unwind back to it." },
      { selector: "#board", title: "Marks", text: "A pin starts it. Splints stay straight, joints bend, knots are passed in order." },
      { selector: "#undo-button", title: "Free to change", text: "Undo, unwind and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then the next square, then the whole way round. Only when you ask." },
      { title: "Begin", text: "Start with the moth. Your work is saved as you go." }
    ]
  });
})();
