/* Torn Page: draws the frame, the scraps and their torn edges. Glue only: whether edges meet and the page reads is the engine's answer (page.py). */
(function () {
  "use strict";
  var chosen = null, lastLevel = null;
  var NAMES = ["straight", "wave", "point", "notch", "step", "saw"], SIDES = ["top", "right", "bottom", "left"];
  /* Each tear as [how far along the edge, how far out]. The two scraps on a join use the same line, so they fit like a key. */
  var SHAPES = [
    [[0, 0], [1, 0]],
    [[0, 0], [0.15, 6], [0.25, 8], [0.35, 6], [0.5, 0], [0.65, -6], [0.75, -8], [0.85, -6], [1, 0]],
    [[0, 0], [0.5, 10], [1, 0]],
    [[0, 0], [0.34, 0], [0.34, -9], [0.66, -9], [0.66, 0], [1, 0]],
    [[0, 0], [0.3, -8], [0.5, -8], [0.5, 8], [0.7, 8], [1, 0]],
    [[0, 0], [0.17, 8], [0.33, -4], [0.5, 8], [0.67, -4], [0.83, 8], [1, 0]]
  ];

  function outline(edges) {
    var points = [];
    edges.forEach(function (shape, side) {
      var line = SHAPES[shape].map(function (p) {
        var t = p[0] * 100, o = p[1];
        return side === 0 ? [t, o] : side === 1 ? [100 + o, t] : side === 2 ? [t, 100 + o] : [o, t];
      });
      if (side >= 2) line.reverse();
      points = points.concat(line);
    });
    return "M" + points.map(function (p) { return p[0].toFixed(1) + " " + p[1].toFixed(1); }).join(" L") + " Z";
  }

  function paint(button, scrap, api) {
    var s = api.svg("svg", { viewBox: "-11 -11 122 122", preserveAspectRatio: "none", "class": "scrap-paper", "aria-hidden": "true", focusable: "false" }, button);
    api.svg("path", { d: outline(scrap.edges), "vector-effect": "non-scaling-stroke" }, s);
    var words = api.el("span", "scrap-text");
    words.setAttribute("aria-hidden", "true");
    scrap.text.forEach(function (line) { words.appendChild(api.el("span", null, line)); });
    button.appendChild(words);
  }

  function press(board, api, spot) {
    var there = board.spots[spot];
    if (chosen === null || there === chosen) {
      if (there === null) { api.toast("Choose a scrap from the pile first."); api.announce("Choose a scrap first."); return; }
      var lifted = api.move({ do: "lift", spot: spot });
      if (lifted && lifted.ok) { chosen = there; api.redraw(); }
      return;
    }
    var placing = chosen;
    chosen = null;
    var done = api.move({ do: "place", piece: placing, spot: spot });
    if (!done || !done.ok) { chosen = placing; api.redraw(); }
  }

  function draw(holder, view, api) {
    var board = view.board;
    if (view.level.id !== lastLevel) { lastLevel = view.level.id; chosen = null; }
    var marks = board.marks || {};
    var frame = api.el("div", "frame cols" + board.cols);
    frame.style.setProperty("--cols", board.cols);
    frame.style.setProperty("--rows", board.rows);
    holder.classList.add("beside");      // on a wide window the pile sits beside the frame
    frame.setAttribute("role", "group");
    frame.setAttribute("aria-label", "The page frame");
    board.spots.forEach(function (id, spot) {
      var scrap = id === null ? null : board.scraps[id];
      var where = "Row " + (Math.floor(spot / board.cols) + 1) + ", column " + (spot % board.cols + 1);
      var broken = board.bad.filter(function (b) { return b[0] === spot; }).map(function (b) { return SIDES[b[1]]; });
      var b = api.el("button", "space" + (scrap ? " filled" : "") + (marks.spot === spot ? " mark" : ""));
      b.type = "button";
      b.dataset.key = "spot-" + spot;
      b.dataset.spot = spot;
      b.setAttribute("aria-label", where + ", " + (scrap ? scrap.words + (broken.length ? "; does not meet on the " + broken.join(" and ") : "") : "empty") +
        (marks.spot === spot ? ", suggested" : ""));
      if (scrap) paint(b, scrap, api);
      broken.forEach(function (side) { var x = api.el("span", "cross cross-" + side, "✕"); x.setAttribute("aria-hidden", "true"); b.appendChild(x); });
      b.addEventListener("click", function () { press(board, api, spot); });
      frame.appendChild(b);
    });
    frame.addEventListener("keydown", function (event) {
      var step = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -board.cols, ArrowDown: board.cols }[event.key];
      if (!step || event.target.dataset.spot === undefined) return;
      event.preventDefault();
      var next = frame.querySelector('[data-spot="' + (+event.target.dataset.spot + step) + '"]');
      if (next) next.focus();
    });
    holder.appendChild(frame);

    var pile = api.el("div", "tray pile cols" + board.cols);
    pile.setAttribute("role", "group");
    pile.setAttribute("aria-label", "Loose scraps");
    board.scraps.filter(function (s) { return !s.placed; }).forEach(function (scrap) {
      var b = api.el("button", "scrap");
      b.type = "button";
      b.dataset.key = "scrap-" + scrap.id;
      b.dataset.scrap = scrap.id;
      b.setAttribute("aria-pressed", String(chosen === scrap.id));
      b.setAttribute("aria-label", "Scrap: " + scrap.words + (marks.piece === scrap.id ? ", suggested" : ""));
      if (marks.piece === scrap.id) b.classList.add("mark");
      paint(b, scrap, api);
      b.addEventListener("click", function () { chosen = chosen === scrap.id ? null : scrap.id; api.redraw(); });
      pile.appendChild(b);
    });
    holder.appendChild(pile);

    if (board.page.length) {
      var whole = api.el("p", "whole-page", board.page.map(function (l) { return l.trim(); }).join(" ").trim());
      holder.appendChild(whole);
    }
  }

  window.NoyvjLibrary.start({
    slug: "library-torn",
    modules: ["page.py", "levels.py", "rules.py"],
    words: { done: "Mended.", locked: "Still in pieces" },
    draw: draw,
    tutorial: [
      { title: "A ledger in pieces", text: "Lay the scraps back in the frame so the tears meet and the words read on. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Pick and lay", text: "Tap a scrap in the pile, then a space in the frame. Tap a laid scrap to lift it." },
      { selector: "#board", title: "Edges and words", text: "Torn edges must have the same shape on both sides, and the outside of the page is straight. Then check that it reads." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one marked space, then the whole page. Only when you ask." },
      { title: "Begin", text: "Start with the first leaf. Your work is saved as you go." }
    ]
  });
})();
