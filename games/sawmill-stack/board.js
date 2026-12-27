/* Log Stack: draws the cradle and the yard of logs. Glue only: what tips is the engine's answer (physics.py, rules.py). */
(function () {
  "use strict";
  var chosen = null, flips = {}, lastLevel = null;

  function weightsOf(log) { var w = log.weights.slice(); if (flips[log.id]) w.reverse(); return w; }

  function logButton(log, api) {
    var b = api.el("button", log.placed ? "used" : "");
    b.type = "button";
    b.dataset.key = "log-" + log.id;
    b.dataset.log = log.id;
    var weights = weightsOf(log);
    var bar = api.el("span", "logbar tone" + log.tone);
    bar.setAttribute("aria-hidden", "true");
    weights.forEach(function (w) { bar.appendChild(api.el("span", w > 1 ? "heavy" : "", String(w))); });
    b.appendChild(bar);
    b.appendChild(api.el("span", null, "Log " + log.letter + (log.placed ? " (stacked)" : "")));
    b.setAttribute("aria-pressed", String(chosen === log.id));
    b.setAttribute("aria-label", "Log " + log.letter + ", " + weights.length + " long, weights from left " + weights.join(", ") +
      (log.placed ? ", in the cradle" : ""));
    b.addEventListener("click", function () { chosen = chosen === log.id ? null : log.id; api.redraw(); });
    return b;
  }

  function flip(api) {
    if (chosen === null) { api.announce("Choose a log first."); return; }
    flips[chosen] = !flips[chosen];
    api.redraw();
    api.announce("Log flipped.");
  }

  function press(board, api, r, c) {
    var cell = board.cells[r][c];
    if (cell.log !== undefined) {
      var reply = api.move({ do: "lift", log: cell.log });
      if (reply && reply.ok) { chosen = cell.log; api.redraw(); }
      return;
    }
    if (chosen === null) { api.toast("Choose a log from the yard first."); api.announce("Choose a log first."); return; }
    var was = chosen;
    var done = api.move({ do: "drop", log: was, col: c, flip: flips[was] ? 1 : 0 });
    if (done && done.ok) { chosen = null; api.redraw(); }
  }

  function draw(holder, view, api) {
    var board = view.board;
    if (view.level.id !== lastLevel) { lastLevel = view.level.id; chosen = null; flips = {}; }
    // a stacked log knows whether it went in flipped (after a reload, undo or the shown answer), so lifting it keeps that
    board.logs.forEach(function (log) { if (log.placed) flips[log.id] = log.flip; });
    var marked = (board.marks && board.marks.cells) || [];
    api.grid(holder, board.rows, board.cols, function (r, c) {
      var cell = board.cells[r][c];
      var mark = marked.some(function (s) { return s[0] === cell.row && s[1] === c; });
      if (cell.log === undefined) {
        return { cls: "open" + (mark ? " mark" : ""), label: "Height " + (cell.row + 1) + ", column " + (c + 1) + ", empty" + (mark ? ", suggested" : "") };
      }
      return {
        text: cell.first ? cell.letter + " " + cell.weight : String(cell.weight),
        cls: "wood tone" + cell.tone + (cell.first ? " first" : "") + (cell.last ? " last" : "") + (cell.weight > 1 ? " heavy" : "") +
          (cell.point ? " point" : "") + (mark ? " mark" : ""),
        label: "Height " + (cell.row + 1) + ", column " + (c + 1) + ", log " + cell.letter + ", weight " + cell.weight + (cell.point ? ", balance point" : "")
      };
    }, function (r, c) { press(board, api, r, c); }, "Cradle, top row first");
    var ground = api.el("div", "ground");
    ground.style.maxWidth = (board.cols * 3.6) + "rem";
    holder.appendChild(ground);
    var tray = api.el("div", "tray");
    tray.setAttribute("role", "group");
    tray.setAttribute("aria-label", "Logs in the yard");
    board.logs.forEach(function (log) { tray.appendChild(logButton(log, api)); });
    var flipButton = api.el("button", null, "Flip log (F)");
    flipButton.type = "button";
    flipButton.dataset.key = "flip";
    flipButton.addEventListener("click", function () { flip(api); });
    tray.appendChild(flipButton);
    holder.appendChild(tray);
  }

  window.NoyvjSawmill.start({
    slug: "sawmill-stack",
    modules: ["physics.py", "levels.py", "rules.py"],
    words: { done: "Stacked.", locked: "Not yet stacked" },
    draw: draw,
    key: function (event, api) { if (event.key.toLowerCase() === "f") { flip(api); return true; } return false; },
    tutorial: [
      { title: "The woodcutter's cradle", text: "Stack every log so the pile stands. Each pile you finish is a woodpile for the winter. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Choose and drop", text: "Pick a log from the yard, then tap a column. The log drops until it meets the ground or a log." },
      { selector: "#board", title: "Balance", text: "Each square shows its weight. The small triangle is a log's balance point, and it has to stay over what holds it." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing, and you can tap a top log to lift it." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then a marked place, then every step. Only when you ask." },
      { title: "Begin", text: "Start with the kindling box. Your work is saved as you go." }
    ]
  });
})();
