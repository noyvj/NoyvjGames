/* Keeper's Table: draws the coasters or skittles and the turns so far. Glue only: the keeper's answers and who wins are the engine's (play.py). */
(function () {
  "use strict";
  var two = false, lastLevel = null;

  function coasterPicture(parent, api) {
    var s = api.svg("svg", { viewBox: "0 0 32 32", "aria-hidden": "true", focusable: "false", "class": "piece-art" }, parent);
    api.svg("circle", { cx: 16, cy: 16, r: 14, fill: "#a87a45", stroke: "#5e3f23", "stroke-width": 2 }, s);
    api.svg("circle", { cx: 16, cy: 16, r: 8, fill: "none", stroke: "#e9d3a6", "stroke-width": 2 }, s);
  }
  function pinPicture(parent, api, standing) {
    var s = api.svg("svg", { viewBox: "0 0 24 40", "aria-hidden": "true", focusable: "false", "class": "piece-art" }, parent);
    if (standing) {
      api.svg("path", { d: "M12 3c4 0 5 4 3 8-1 3 0 5 2 9 3 7 2 12-1 17H8c-3-5-4-10-1-17 2-4 3-6 2-9-2-4-1-8 3-8z", fill: "#e9d3a6", stroke: "#5e3f23", "stroke-width": 1.5 }, s);
      api.svg("path", { d: "M9 15h6", stroke: "#a8503f", "stroke-width": 2.5 }, s);
    } else {
      api.svg("path", { d: "M3 36h18", stroke: "#8a9094", "stroke-width": 3, "stroke-dasharray": "3 3" }, s);
    }
  }

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {}, pins = board.kind === "pins";
    if (view.level.id !== lastLevel) { lastLevel = view.level.id; two = false; }
    var over = board.result !== "yours";
    holder.appendChild(api.el("p", "rule-line", board.rule));

    if (pins) {
      var modes = api.el("div", "modes");
      modes.setAttribute("role", "group");
      modes.setAttribute("aria-label", "How many skittles to knock");
      [[false, "Knock one"], [true, "Knock two side by side"]].forEach(function (m) {
        var b = api.el("button", null, m[1]);
        b.type = "button";
        b.dataset.key = "mode-" + (m[0] ? 2 : 1);
        b.setAttribute("aria-pressed", String(two === m[0]));
        b.addEventListener("click", function () { two = m[0]; api.redraw(); });
        modes.appendChild(b);
      });
      holder.appendChild(modes);
    }

    var offset = 0;
    board.rows.forEach(function (row, r) {
      var box = api.el("div", "table-row");
      var label = (pins ? "Shelf " : "Row ") + (r + 1) + (pins ? "" : ": " + row + " left");
      box.appendChild(api.el("p", "row-label", label));
      var line = api.el("div", pins ? "pins" : "coasters");
      line.setAttribute("role", "group");
      line.setAttribute("aria-label", label);
      if (pins) {
        line.style.setProperty("--count", row.length);
        row.forEach(function (standing, i) {
          var at = offset + i, n = two ? 2 : 1;
          var b = api.el("button", "pin");
          b.type = "button";
          b.dataset.key = "pin-" + at;
          b.dataset.at = at;
          b.disabled = over || !standing || (two && !row[i + 1]);
          var hinted = marks.at !== undefined && at >= marks.at && at < marks.at + marks.n;
          if (hinted) b.classList.add("mark");
          b.setAttribute("aria-label", "Shelf " + (r + 1) + " skittle " + (i + 1) + (standing ? "" : ", knocked down") +
            (two && standing && row[i + 1] ? ", knocks this and the next" : "") + (hinted ? ", suggested" : ""));
          pinPicture(b, api, standing);
          b.addEventListener("click", function () { api.move({ do: "take", at: at, n: n }); });
          line.appendChild(b);
        });
        offset += row.length;
      } else {
        for (var i = 0; i < row; i++) {
          (function (i) {
            var n = row - i;
            var b = api.el("button", "coaster");
            b.type = "button";
            b.dataset.key = "coaster-" + r + "-" + i;
            b.dataset.row = r;
            b.dataset.n = n;
            b.disabled = over || Boolean(board.takes && board.takes.indexOf(n) === -1);
            var hinted = marks.at === r && marks.n === n;
            if (hinted) b.classList.add("mark");
            b.setAttribute("aria-label", "Row " + (r + 1) + ": take " + n + (hinted ? ", suggested" : ""));
            coasterPicture(b, api);
            b.appendChild(api.el("span", "take-count", board.takes && board.takes.indexOf(n) === -1 ? "" : "\u2212" + n));
            b.addEventListener("click", function () { api.move({ do: "take", at: r, n: n }); });
            line.appendChild(b);
          })(i);
        }
        if (!row) line.appendChild(api.el("span", "note", "This row is empty."));
      }
      box.appendChild(line);
      holder.appendChild(box);
    });

    if (board.log.length) {
      holder.appendChild(api.el("h3", "notes-heading", "Turns so far"));
      var log = api.el("ol", "turns");
      board.log.forEach(function (text) { log.appendChild(api.el("li", null, text)); });
      holder.appendChild(log);
    }
  }

  window.NoyvjTavern.start({
    slug: "tavern-table",
    modules: ["play.py", "levels.py", "rules.py"],
    words: { done: "Chalked up:", locked: "No mark yet" },
    draw: draw,
    key: function (event, api) {
      var view = api.view();
      if (view.board.kind !== "pins" || (event.key !== "1" && event.key !== "2")) return false;
      two = event.key === "2";
      api.redraw();
      return true;
    },
    tutorial: [
      { title: "Play the keeper", text: "Beat Hedda at a small table game. Every game can be won. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Your turn", text: "Read the rule line, then tap the pieces you want to take. The keeper answers straight away." },
      { selector: "#undo-button", title: "Take it back", text: "Undo takes back your turn and the keeper's reply. Clear deals the game again." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one good turn, then a whole winning line. Only when you ask." },
      { title: "Begin", text: "Start with seven coasters. Your work is saved as you go." }
    ]
  });
})();
