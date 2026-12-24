/* Last Line, part 2: the garden board. A square grid of cells; plinths are the only buttons on it. Draws what the engine says, nothing more. */
(function () {
  "use strict";

  var A = window.LastLineApp;
  var $ = A.$, el = A.el;
  var NAMES = { "#": "c-hedge", ".": "c-open", b: "c-bud", w: "c-wither", P: "c-pad", G: "c-gate", T: "c-tower" };
  var ARROWS = { north: "▼", south: "▲", west: "▶", east: "◀" };
  var cells = [];
  var builtSize = 0;

  function side(gate, size) {
    return gate.y === 0 ? "north" : gate.y === size - 1 ? "south" : gate.x === 0 ? "west" : "east";
  }

  function build(size) {
    var board = $("board");
    board.textContent = "";
    cells = [];
    board.style.setProperty("--n", size);
    for (var i = 0; i < size * size; i++) {
      var node = el("div", "cell");
      node.setAttribute("aria-hidden", "true");
      board.appendChild(node);
      cells.push(node);
    }
    builtSize = size;
    $("shot-layer").setAttribute("viewBox", "0 0 " + size + " " + size);
    $("mark-layer").setAttribute("viewBox", "0 0 " + size + " " + size);
  }

  /* `codes` and `routes` are passed in so the replay can show the maze the wave is actually walking. */
  A.drawBoard = function (codes, routes, forReplay) {
    var v = A.view, board = v.board, size = board.size;
    A.shownCodes = codes;
    if (builtSize !== size) build(size);
    var showRoute = !forReplay && A.settings().route || forReplay;
    var showForecast = !forReplay && A.settings().forecast;
    var onRoute = {};
    if (showRoute) routes.forEach(function (path) { path.forEach(function (c) { onRoute[c] = true; }); });
    var pads = {}, gates = {};
    v.pads.forEach(function (p) { pads[p.cell] = p; });
    board.gates.forEach(function (g) { gates[g.cell] = g; });

    for (var i = 0; i < codes.length; i++) {
      var code = codes[i];
      if (code === "b" && !showForecast) code = ".";
      if (code === "w" && !showForecast) code = "#";
      var node = cells[i];
      var cls = "cell " + NAMES[code] + (onRoute[i] ? " on-route" : "");
      var pad = pads[i];
      if (pad) {
        cls += (pad.high ? " high" : "") + (pad.tower ? " built tower-" + pad.tower.id : "") + (A.selected === i ? " selected" : "");
        var btn = node.firstChild;
        if (!btn || btn.tagName !== "BUTTON") {
          node.textContent = "";
          node.removeAttribute("aria-hidden");
          btn = A.button("pad-btn");
          btn.setAttribute("data-touch-exempt", "");
          btn.setAttribute("data-cell", i);
          btn.setAttribute("data-testid", "last-line-pad-" + pad.letter);
          node.appendChild(btn);
        }
        var label = pad.tower ? pad.tower.letter + pad.tower.level : pad.letter;
        A.setText(btn, label);
        btn.setAttribute("aria-pressed", String(A.selected === i));
        btn.setAttribute("aria-label", A.padLabel(pad));
      } else {
        if (node.firstChild && node.firstChild.tagName === "BUTTON") node.setAttribute("aria-hidden", "true");
        var text = code === "T" ? "♜" : gates[i] ? ARROWS[side(gates[i], size)] + gates[i].n : "";
        A.setText(node, text);
      }
      if (node.className !== cls) node.className = cls;
    }
  };

  A.padLabel = function (pad) {
    var out = "Plinth " + pad.letter + (pad.high ? ", raised" : "") + ", column " + (pad.x + 1) + " row " + (pad.y + 1) + ", ";
    if (pad.tower) return out + pad.tower.name + " level " + pad.tower.level + ", reaches " + pad.tower.cover + " steps of the coming way";
    return out + "empty, a Thorn Bow would reach " + pad.cover.thorn + " steps of the coming way";
  };

  A.select = function (cell, focusChip) {
    A.selected = cell;
    A.render();
    if (focusChip) {
      var chip = document.querySelector('#pad-chips [data-cell="' + cell + '"]');
      if (chip) chip.focus();
    }
  };

  /* Arrow keys move between plinths by where they stand: the nearest one in that direction. */
  A.neighbourPad = function (from, dx, dy) {
    var here = A.view.pads.filter(function (p) { return p.cell === from; })[0];
    if (!here) return null;
    var best = null, bestScore = 1e9;
    A.view.pads.forEach(function (p) {
      var along = (p.x - here.x) * dx + (p.y - here.y) * dy;
      if (p.cell === from || along <= 0) return;
      var across = Math.abs((p.x - here.x) * dy) + Math.abs((p.y - here.y) * dx);
      var score = along + across * 2;
      if (score < bestScore) { best = p; bestScore = score; }
    });
    return best ? best.cell : null;
  };

  A.wireBoard = function () {
    $("board").addEventListener("click", function (e) {
      var btn = e.target.closest ? e.target.closest("[data-cell]") : null;
      if (btn && !A.replay) A.select(Number(btn.getAttribute("data-cell")));
    });
    $("board").addEventListener("keydown", function (e) {
      var step = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] }[e.key];
      var btn = e.target.closest ? e.target.closest("[data-cell]") : null;
      if (!step || !btn) return;
      e.preventDefault();
      var next = A.neighbourPad(Number(btn.getAttribute("data-cell")), step[0], step[1]);
      if (next !== null) {
        A.select(next);
        var node = document.querySelector('#board [data-cell="' + next + '"]');
        if (node) node.focus();
      }
    });
  };

  // The maze as it will stand once the wave is sent: budding squares are hedge, withering ones are open. Looking only.
  var held = false, pinned = false;
  A.previewing = function () { return (held || pinned) && !A.replay && Boolean(A.view) && !A.view.run.over; };
  function redraw() {
    var on = A.previewing();
    var codes = A.view.board.cells;
    if (on) codes = codes.replace(/b/g, "#").replace(/w/g, ".");
    if (!A.replay) A.drawBoard(codes, A.view.board.routes, false);
    $("preview-note").hidden = !on;
    $("preview-button").setAttribute("aria-pressed", String(pinned));
    document.getElementById("board-view").classList.toggle("previewing", on);
  }
  A.setPreview = function (on, holding) {
    if (!A.view) return;
    var before = A.previewing();
    if (holding) held = on;
    else {
      pinned = on;
      if (!on) held = false;
    }
    redraw();
    if (A.previewing() !== before) A.announce(A.previewing() ? "Showing next wave's maze." : "Showing the garden as it stands.");
  };
  A.renderers.push(function () {
    if (A.replay) held = pinned = false;
    redraw();
  });

  $("preview-button").addEventListener("click", function () { A.setPreview(!pinned); });
  if (A.isPc) {
    document.addEventListener("keydown", function (e) {
      if (e.key.toLowerCase() !== "f" || e.repeat || A.keysBusy(e) || A.replay) return;
      e.preventDefault();
      A.setPreview(true, true);
    });
    document.addEventListener("keyup", function (e) { if (e.key.toLowerCase() === "f" && held) A.setPreview(false, true); });
    window.addEventListener("blur", function () { if (held) A.setPreview(false, true); });
  }
})();
