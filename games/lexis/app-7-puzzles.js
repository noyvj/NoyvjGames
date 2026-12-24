/* Lexis, part 7: the puzzle side rooms (each registers one drawing function in A.roomViews). */
(function () {
  "use strict";

  var A = window.LexisApp;
  var roomEl = A.roomEl, roomButton = A.roomButton, roomSvg = A.roomSvg, roomViews = A.roomViews;
  var said = {};          // the last answer to a Check, by level, so it survives the redraw

  // ---- tally crates (R4-PX-16) -----------------------------------------------------------------
  function strokes(groups) {
    var row = roomEl("span", "tally-row");
    row.setAttribute("role", "img");
    row.setAttribute("aria-label", groups.map(function (n) { return n ? "a group of " + n + " strokes" : "an empty group"; }).join(", "));
    groups.forEach(function (n) {
      var width = n ? n * 5 + 4 : 16;
      var box = roomSvg("svg", { viewBox: "0 0 " + width + " 20", width: width, height: 20, "aria-hidden": "true", "class": "tally-group" });
      if (!n) box.appendChild(roomSvg("circle", { cx: 8, cy: 10, r: 4 }));
      for (var i = 0; i < n; i++) box.appendChild(roomSvg("path", { d: "M" + (i * 5 + 4) + " 3 L" + (i * 5 + 4) + " 17" }));
      row.appendChild(box);
    });
    return row;
  }

  roomViews.bases = function (room, body, call, result) {
    if (result) said[result.level] = result.right + " of " + result.total + " readings are right.";
    room.levels.forEach(function (level, index) {
      var card = roomEl("section", "room-card" + (level.done ? " room-card-done" : ""));
      card.appendChild(roomEl("h4", "", (level.done ? "✔ " : "") + "Crate " + (index + 1)));
      level.samples.forEach(function (sample) {
        var line = roomEl("p", "tally-line");
        line.appendChild(strokes(sample.groups));
        line.appendChild(roomEl("span", "", "holds " + sample.amount));
        card.appendChild(line);
      });
      var inputs = level.targets.map(function (groups, t) {
        var line = roomEl("p", "tally-line");
        line.appendChild(strokes(groups));
        if (level.done) {
          line.appendChild(roomEl("span", "", "holds " + level.solved[t]));
          card.appendChild(line);
          return null;
        }
        var input = roomEl("input", "tally-input");
        input.type = "number";
        input.min = "0";
        input.inputMode = "numeric";
        input.setAttribute("aria-label", "Crate " + (index + 1) + ", unlabelled crate " + (t + 1));
        input.dataset.key = level.id + "-in" + t;
        input.value = (said[level.id + ":typed"] || [])[t] || "";
        input.addEventListener("input", function () { (said[level.id + ":typed"] = said[level.id + ":typed"] || [])[t] = input.value; });
        line.appendChild(input);
        card.appendChild(line);
        return input;
      });
      if (level.done) card.appendChild(roomEl("p", "note", level.rule));
      else {
        card.appendChild(roomButton("Check", level.id + "-check", function () {
          call("check", { level: level.id, answers: inputs.map(function (i) { return i.value === "" ? null : Number(i.value); }) });
        }));
        card.appendChild(roomEl("p", "note", said[level.id] || ""));
      }
      body.appendChild(card);
    });
  };
  // ---- sign tiles (R4-PX-17) -------------------------------------------------------------------
  var tileLevel = 0, tileMoves = {};       // the moves made on each board this visit
  var TILE_WORDS = { R: "STONE", B: "BEACON", S: "SOLID", L: "LOOSE", H: "HOME", r: "●", b: "▲" };

  roomViews.tiles = function (room, body, call, result) {
    var board = result || room.board;
    tileLevel = board.level;
    tileMoves[tileLevel] = board.moves;
    var solved = room.levels.slice();
    if (board.won) solved[board.level] = true;
    function play(moves, key) { call("play", { level: tileLevel, moves: moves }, key); }
    function move(letter, key) { if (!board.won) play(board.moves + letter, key); }

    var picker = roomEl("div", "token-buttons");
    picker.setAttribute("role", "group");
    picker.setAttribute("aria-label", "Boards");
    solved.forEach(function (done, i) {
      var pick = roomButton((done ? "✔ " : "") + (i + 1), "tile-level" + i, function () {
        tileLevel = i;
        call("play", { level: i, moves: tileMoves[i] || "" });
      });
      pick.setAttribute("aria-label", "Board " + (i + 1) + (done ? ", done" : ""));
      pick.setAttribute("aria-pressed", String(i === board.level));
      picker.appendChild(pick);
    });
    body.appendChild(picker);

    var grid = roomEl("div", "tile-grid");
    grid.tabIndex = 0;
    grid.dataset.key = "tile-grid";
    grid.style.gridTemplateColumns = "repeat(" + board.width + ", minmax(0, 1fr))";
    var described = [];
    board.cells.forEach(function (cell) {
      var square = roomEl("span", "tile-cell" + (cell.wall ? " tile-wall" : "") + (cell.thing && cell.thing === cell.thing.toUpperCase() ? " tile-sign" : ""));
      square.setAttribute("aria-hidden", "true");
      square.textContent = (cell.probe ? "◉" : "") + (TILE_WORDS[cell.thing] || "");
      grid.appendChild(square);
      var what = [cell.probe ? "probe" : "", cell.name].filter(Boolean).join(" on ");
      if (what) described.push(what + " at row " + cell.y + " column " + cell.x);
    });
    grid.setAttribute("role", "img");
    grid.setAttribute("aria-label", "Board " + (board.level + 1) + ". " + described.join("; ") + ". Arrow keys move the probe.");
    grid.addEventListener("keydown", function (e) {
      var letter = { ArrowUp: "U", ArrowDown: "D", ArrowLeft: "L", ArrowRight: "R" }[e.key];
      if (letter) { e.preventDefault(); move(letter, "tile-grid"); }
      else if (e.key === "Backspace" || e.key === "z") { e.preventDefault(); play(board.moves.slice(0, -1), "tile-grid"); }
      else if (e.key === "r") { e.preventDefault(); play("", "tile-grid"); }
    });
    body.appendChild(grid);

    var pad = roomEl("div", "builder");
    [["U", "↑ Up"], ["L", "← Left"], ["D", "↓ Down"], ["R", "→ Right"]].forEach(function (d) {
      pad.appendChild(roomButton(d[1], "tile-" + d[0], function () { move(d[0]); }));
    });
    pad.appendChild(roomButton("Undo", "tile-undo", function () { play(board.moves.slice(0, -1)); }));
    pad.appendChild(roomButton("Restart", "tile-restart", function () { play(""); }));
    body.appendChild(pad);

    var status = roomEl("p", "station-text", (board.won ? "Board " + (board.level + 1) + " finished. " : "") +
      "Rules now: " + (board.rules.length ? board.rules.join(", ") : "none") + ". Moves: " + board.moves.length + ".");
    status.setAttribute("role", "status");
    body.appendChild(status);
    body.appendChild(roomEl("p", "note", "A thing sign with a property sign just right of it or below it makes a rule. " +
      "◉ is your probe, ● a stone, ▲ a beacon. Arrow keys, Backspace to undo and R to restart work while the board is selected."));
  };
  // ---- path panels (R4-PX-18) ------------------------------------------------------------------
  var panelNow = 0, drawn = {};        // the path drawn on each panel this visit

  roomViews.paths = function (room, body, call, result) {
    var index = result ? result.panel : panelNow;
    panelNow = index;
    var panel = room.panels[index];
    var path = drawn[index] = drawn[index] || [];
    function redraw(key) { call("", {}, key); }

    var picker = roomEl("div", "token-buttons");
    picker.setAttribute("role", "group");
    picker.setAttribute("aria-label", "Panels");
    room.panels.forEach(function (p, i) {
      var pick = roomButton((p.done ? "✔ " : "") + (i + 1), "path-panel" + i, function () { panelNow = i; redraw(); });
      pick.setAttribute("aria-label", "Panel " + (i + 1) + (p.done ? ", done" : ""));
      pick.setAttribute("aria-pressed", String(i === index));
      picker.appendChild(pick);
    });
    body.appendChild(picker);

    var grid = roomEl("div", "path-grid");
    grid.style.gridTemplateColumns = "repeat(" + panel.width + ", minmax(0, 1fr))";
    var buttons = [];
    panel.cells.forEach(function (cell, i) {
      var at = path.indexOf(i);
      var square = roomButton("", "path-cell" + i, function () {
        if (path.length && path[path.length - 1] === i) path.pop();
        else if (path.indexOf(i) === -1) {
          var last = path[path.length - 1], w = panel.width;
          var beside = path.length && Math.abs(Math.floor(last / w) - Math.floor(i / w)) + Math.abs(last % w - i % w) === 1;
          if (beside || (!path.length && cell.start)) path.push(i);
        }
        redraw("path-cell" + i);
      }, "path-cell" + (cell.start ? " path-start" : "") + (cell.end ? " path-end" : "") + (at > -1 ? " path-on" : "") + (cell.off ? " path-off" : ""));
      if (cell.off) { square.tabIndex = -1; square.setAttribute("aria-hidden", "true"); }
      if (cell.marks) square.appendChild(A.tokenNode(cell.marks));
      else if (cell.paths.length) square.appendChild(A.roomSign(cell.paths, cell.label));
      if (cell.dot) square.appendChild(roomEl("span", "path-dot", "•"));
      if (at > -1) square.appendChild(roomEl("span", "path-step", String(at + 1)));
      square.setAttribute("aria-label", cell.label + ", row " + (Math.floor(i / panel.width) + 1) + " column " + (i % panel.width + 1) +
        (cell.start ? ", start" : "") + (cell.end ? ", finish" : "") + (cell.dot ? ", dotted" : "") + (at > -1 ? ", step " + (at + 1) : ""));
      square.addEventListener("keydown", function (e) {
        var move = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -panel.width, ArrowDown: panel.width }[e.key];
        if (move && buttons[i + move]) { e.preventDefault(); e.stopPropagation(); buttons[i + move].focus(); }
      });
      buttons.push(square);
      grid.appendChild(square);
    });
    body.appendChild(grid);

    var row = roomEl("div", "builder");
    row.appendChild(roomButton("Back one", "path-back", function () { path.pop(); redraw(); }));
    row.appendChild(roomButton("Clear", "path-clear", function () { path.length = 0; redraw(); }));
    row.appendChild(roomButton("Check path", "path-check", function () { call("draw", { panel: index, path: path }); }));
    body.appendChild(row);
    var status = roomEl("p", "station-text", result && result.text ? result.text : (panel.done ? "Panel finished." : "Start at the ringed cell and press the cells in order."));
    status.setAttribute("role", "status");
    body.appendChild(status);
  };
  // ---- a message drawn word by word, shared by the rooms that show messages ----------------------
  function message(words) {
    var row = roomEl("span", "room-message");
    words.forEach(function (word) {
      if (word.marks) {
        var token = A.tokenNode(word.marks);
        token.setAttribute("role", "img");
        token.setAttribute("aria-label", word.label);
        row.appendChild(token);
      } else row.appendChild(A.roomSign(word.paths, word.label));
    });
    return row;
  }

  // ---- grammar filter (R4-PX-13) ---------------------------------------------------------------
  var ticked = {};          // verdicts by round, kept through redraws

  roomViews.filter = function (room, body, call, result) {
    if (result) said[result.round] = result.right + " of your " + result.total + " verdicts are right.";
    room.rounds.forEach(function (round, index) {
      var card = roomEl("section", "room-card" + (round.done ? " room-card-done" : ""));
      card.appendChild(roomEl("h4", "", (round.done ? "✔ " : "") + "Round " + (index + 1) + ": planet " +
        ({ pulse: 1, compound: 2, bridge: 3 })[round.planet]));
      var picks = ticked[round.id] = ticked[round.id] || {};
      round.messages.forEach(function (words, i) {
        var line = roomEl("label", "tally-line");
        if (round.done) line.appendChild(roomEl("span", "", round.readable[i] ? "✔ readable" : "✘ garbled"));
        else {
          var box = roomEl("input");
          box.type = "checkbox";
          box.checked = Boolean(picks[i]);
          box.dataset.key = round.id + "-" + i;
          box.setAttribute("aria-label", "Message " + (i + 1) + " is readable");
          box.addEventListener("change", function () { picks[i] = box.checked; });
          line.appendChild(box);
        }
        line.appendChild(message(words));
        card.appendChild(line);
      });
      if (!round.done) {
        card.appendChild(roomButton("Check verdicts", round.id + "-check", function () {
          call("sort", { round: round.id, picks: round.messages.map(function (_w, i) { return picks[i] ? i : null; }).filter(function (i) { return i !== null; }) });
        }));
        card.appendChild(roomEl("p", "note", said[round.id] || "Tick each message the world could read, then check."));
      }
      body.appendChild(card);
    });
    body.appendChild(roomEl("p", "note", "Rounds for planets 2 and 3 appear once you have made contact there."));
  };

  // what the other parts use (see the File map in CLAUDE.md)
  A.roomMessage = message;
})();
