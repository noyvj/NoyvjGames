/* Map Restoration: draws the frame, its pencil marks and the fragments. Glue only: whether coasts and roads carry on is the engine's answer (chart.py). */
(function () {
  "use strict";
  var chosen = null, lastLevel = null;
  var SIDES = ["top", "right", "bottom", "left"];
  var CORNERS = [[0, 0], [100, 0], [100, 100], [0, 100]];
  var LANDMARKS = {
    "cabin": "M36 56V44l14-11 14 11v12z M46 56v-8h8v8", "well": "M38 54h24v-8H38z M40 46l10-10 10 10", "mill": "M44 58l3-20h6l3 20z M50 38l12-10 M50 38l-12-10 M50 38l12 10 M50 38l-12 10",
    "standing stone": "M42 60l2-24 6-6 7 5 1 25z", "bell tower": "M42 60V38l8-10 8 10v22z M46 46a4 4 0 0 1 8 0v4h-8z", "orchard": "M38 44a7 7 0 1 0 0.1 0z M62 44a7 7 0 1 0 0.1 0z M50 56a7 7 0 1 0 0.1 0z",
    "lookout": "M40 60l10-30 10 30z M44 48h12"
  };

  /* A point a share of the way along a side (0 top, 1 right, 2 bottom, 3 left), read left to right or top to bottom. */
  function along(side, share) {
    var t = share * 100;
    return side === 0 ? [t, 0] : side === 1 ? [100, t] : side === 2 ? [t, 100] : [0, t];
  }

  function picture(tile, parent, api) {
    var s = api.svg("svg", { viewBox: "0 0 100 100", "class": "fragment", "aria-hidden": "true", focusable: "false" }, parent);
    api.svg("rect", { x: 0, y: 0, width: 100, height: 100, "class": "land" }, s);
    var shape = [], shore = [];
    for (var i = 0; i < 4; i++) {
      var a = tile.corners[i], b = tile.corners[(i + 1) % 4];
      if (a) shape.push(CORNERS[i]);
      if (a !== b) { var mid = along(i, 0.5); shape.push(mid); shore.push(mid); }
    }
    if (shape.length) api.svg("path", { d: "M" + shape.map(String).join(" L") + " Z", "class": "water" }, s);
    /* little ripples, so water is never told by colour alone */
    tile.corners.forEach(function (wet, i) {
      if (!wet) return;
      var x = CORNERS[i][0] ? 70 : 8, y = CORNERS[i][1] ? 82 : 18;
      api.svg("path", { d: "M" + x + " " + y + "q5 -6 11 0t11 0", "class": "ripple" }, s);
    });
    for (var j = 0; j + 1 < shore.length; j += 2) {
      api.svg("path", { d: "M" + shore[j] + " L" + shore[j + 1], "class": "shore" }, s);
    }
    var ends = [];
    tile.roads.forEach(function (point, side) { if (point) ends.push(along(side, point / 4)); });
    if (ends.length) {
      var dry = CORNERS.filter(function (c, i) { return !tile.corners[i]; });
      var cx = 0, cy = 0;
      dry.forEach(function (c) { cx += c[0]; cy += c[1]; });
      var junction = dry.length ? [50 + (cx / dry.length - 50) * 0.35, 50 + (cy / dry.length - 50) * 0.35] : [50, 50];
      ends.forEach(function (end) {
        api.svg("path", { d: "M" + end + " L" + junction, "class": "road-edge" }, s);
      });
      ends.forEach(function (end) {
        api.svg("path", { d: "M" + end + " L" + junction, "class": "road" }, s);
      });
      if (ends.length === 1) api.svg("circle", { cx: junction[0], cy: junction[1], r: 6, "class": "road-end" }, s);
    }
    if (tile.mark) api.svg("path", { d: LANDMARKS[tile.mark], "class": "landmark" }, s);
    return s;
  }

  /* The old frame's pencil marks on the outer sides of one space: a band of ground and a dot where a road leaves. */
  function pencil(mark, parent, api) {
    var s = api.svg("svg", { viewBox: "0 0 100 100", "class": "pencil", "aria-hidden": "true", focusable: "false" }, parent);
    mark.forEach(function (m) {
      m.ends.forEach(function (wet, half) {
        var from = along(m.side, half / 2), to = along(m.side, (half + 1) / 2);
        var x = Math.min(from[0], to[0]), y = Math.min(from[1], to[1]);
        var flat = m.side === 0 || m.side === 2;
        api.svg("rect", { x: flat ? x : (m.side === 1 ? 89 : 0), y: flat ? (m.side === 2 ? 89 : 0) : y, width: flat ? 50 : 11, height: flat ? 11 : 50,
          "class": wet ? "mark-water" : "mark-land" }, s);
      });
      if (m.road) {
        var p = along(m.side, m.road / 4), inward = [[0, 1], [-1, 0], [0, -1], [1, 0]][m.side];
        api.svg("circle", { cx: p[0] + inward[0] * 9, cy: p[1] + inward[1] * 9, r: 8, "class": "mark-road" }, s);
      }
    });
  }

  function markWords(marks) {
    return marks.map(function (m) {
      var ground = m.ends[0] === m.ends[1] ? (m.ends[0] ? "water" : "land") : (m.ends[0] ? "water then land" : "land then water");
      return m.words + " edge " + ground + (m.road ? " with a road " + ["near the start", "in the middle", "near the end"][m.road - 1] : "");
    }).join(", ");
  }

  function press(board, api, spot) {
    var there = board.spots[spot];
    if (chosen === null || there === chosen) {
      if (there === null) { api.toast("Choose a fragment from the pile first."); api.announce("Choose a fragment first."); return; }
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
    holder.classList.add("beside");      // on a wide window the pile sits beside the map
    var frame = api.el("div", "frame");
    frame.style.setProperty("--cols", board.cols);
    frame.style.setProperty("--rows", board.rows);
    frame.setAttribute("role", "group");
    frame.setAttribute("aria-label", "The map frame");
    board.spots.forEach(function (id, spot) {
      var piece = id === null ? null : board.pieces[id];
      var here = board.frame.filter(function (m) { return m.spot === spot; });
      var broken = board.bad.filter(function (b) { return b[0] === spot; }).map(function (b) { return SIDES[b[1]]; });
      var where = "Row " + (Math.floor(spot / board.cols) + 1) + ", column " + (spot % board.cols + 1);
      var b = api.el("button", "space" + (piece ? " filled" : "") + (marks.spot === spot ? " mark" : ""));
      b.type = "button";
      b.dataset.key = "spot-" + spot;
      b.dataset.spot = spot;
      b.setAttribute("aria-label", where + ", " + (piece ? piece.words + (broken.length ? "; does not meet on the " + broken.join(" and ") : "")
        : "empty" + (here.length ? "; frame marks: " + markWords(here) : "")) + (marks.spot === spot ? ", suggested" : ""));
      if (piece) picture(piece, b, api);
      else if (here.length) pencil(here, b, api);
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

    var pile = api.el("div", "tray pile");
    pile.setAttribute("role", "group");
    pile.setAttribute("aria-label", "Loose fragments");
    board.pieces.filter(function (p) { return !p.placed; }).forEach(function (piece) {
      var b = api.el("button", "loose" + (marks.piece === piece.id ? " mark" : ""));
      b.type = "button";
      b.dataset.key = "piece-" + piece.id;
      b.dataset.piece = piece.id;
      b.setAttribute("aria-pressed", String(chosen === piece.id));
      b.setAttribute("aria-label", "Fragment: " + piece.words + (marks.piece === piece.id ? ", suggested" : ""));
      picture(piece, b, api);
      b.addEventListener("click", function () { chosen = chosen === piece.id ? null : piece.id; api.redraw(); });
      pile.appendChild(b);
    });
    holder.appendChild(pile);
  }

  window.NoyvjLibrary.start({
    slug: "library-map",
    modules: ["chart.py", "levels.py", "rules.py"],
    words: { done: "Restored.", locked: "Still in pieces" },
    draw: draw,
    tutorial: [
      { title: "A map in pieces", text: "Lay the fragments back so coasts and roads carry straight on. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Pick and lay", text: "Tap a fragment in the pile, then a space on the frame. Tap a laid fragment to lift it." },
      { selector: "#board", title: "The pencil marks", text: "Marks on the old frame show what the outside edge must be. Water carries little ripples." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one marked space, then the whole map. Only when you ask." },
      { title: "Begin", text: "Start with the home clearing. Your work is saved as you go." }
    ]
  });
})();
