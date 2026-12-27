/* Dream Threads: draws the line of signs, the threads either side of it and the knots. Glue only: crossing and knots are the engine's answer (threads.py). */
(function () {
  "use strict";
  var picked = null, side = 0, lastLevel = null;
  var NAMES = ["Waking side (left)", "Deep side (right)"];
  var SHAPES = {
    moon: "M20 4 A12 12 0 1 0 20 28 A9 12 0 1 1 20 4 Z",
    leaf: "M6 26 Q6 6 27 5 Q26 26 6 26 Z M6 26 L19 13",
    key: "M11 10 a6 6 0 1 0 0.1 0 Z M16 16 L27 27 M22 22 l4 -4 M25 25 l4 -4",
    bell: "M8 23 Q10 8 16 8 Q22 8 24 23 Z M13 26 h6 M16 4 v4",
    boat: "M4 20 H28 L23 27 H9 Z M16 20 V4 L25 17 H16",
    shell: "M16 27 L4 14 Q16 0 28 14 Z M16 27 L11 8 M16 27 L16 5 M16 27 L21 8",
    star: "M16 3 L19.5 12 L29 12.5 L21.5 18.5 L24 28 L16 22.5 L8 28 L10.5 18.5 L3 12.5 L12.5 12 Z",
    cup: "M7 8 H23 V18 Q23 27 15 27 Q7 27 7 18 Z M23 11 Q30 11 28 17 Q27 20 23 20"
  };

  function glyph(api, name) {
    var root = api.svg("svg", { viewBox: "0 0 32 32", "aria-hidden": "true", focusable: "false", "class": "sign-icon" });
    api.svg("path", { d: SHAPES[name] || SHAPES.star }, root);
    return root;
  }

  function wing(api, board, which) {
    var n = board.places.length;
    var root = api.svg("svg", { viewBox: "0 0 100 " + n, preserveAspectRatio: "none", "aria-hidden": "true", focusable: "false", "class": "wing wing-" + which });
    var mirror = function (x) { return which === 0 ? x : 100 - x; };
    board.threads.forEach(function (t) {
      if (t.side !== which) return;
      var reach = 24 + 106 * (t.b - t.a) / (n - 1), ya = t.a + 0.5, yb = t.b + 0.5;
      api.svg("path", { d: "M" + mirror(100) + " " + ya + " C" + mirror(100 - reach) + " " + ya + " " + mirror(100 - reach) + " " + yb + " " + mirror(100) + " " + yb,
        "class": "thread" + (t.bad ? " bad" : "") + " side-" + which, "vector-effect": "non-scaling-stroke" }, root);
    });
    board.knots.forEach(function (k) {
      if (k[0] !== which) return;
      api.svg("path", { d: "M2 " + (k[1] + 1) + " H98", "class": "knot-line", "vector-effect": "non-scaling-stroke" }, root);
    });
    return root;
  }

  function press(board, api, p) {
    var place = board.places[p];
    if (place.partner !== null) {
      picked = null;
      api.move(place.side === side ? { do: "cut", at: p } : { do: "flip", at: p });
      return;
    }
    if (picked === null || picked === p) {
      picked = picked === p ? null : p;
      api.announce(picked === null ? "Put down." : "Holding the " + place.sign + " in place " + (p + 1) + ". Now choose its twin.");
      api.redraw();
      return;
    }
    var first = picked;
    picked = null;
    var done = api.move({ do: "join", a: first, b: p, side: side });
    if (!done || !done.ok) { picked = first; api.redraw(); }
  }

  function chooseSide(api, which) {
    side = which;
    api.announce(NAMES[which] + " chosen.");
    api.redraw();
  }

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {};
    if (view.level.id !== lastLevel) { lastLevel = view.level.id; picked = null; side = 0; }
    var switcher = api.el("div", "sides");
    switcher.setAttribute("role", "group");
    switcher.setAttribute("aria-label", "Which side new threads go");
    NAMES.forEach(function (name, which) {
      var b = api.el("button", "side-choice side-" + which, (side === which ? "\u2713 " : "") + name);
      b.type = "button";
      b.dataset.key = "side-" + which;
      b.dataset.side = which;
      b.setAttribute("aria-pressed", String(side === which));
      b.addEventListener("click", function () { chooseSide(api, which); });
      switcher.appendChild(b);
    });
    holder.appendChild(switcher);
    if (board.depth !== null) holder.appendChild(api.el("p", "note strong", "No more than " + board.depth + " threads may lie one inside another on a side."));

    var dream = api.el("div", "dream");
    dream.style.setProperty("--n", board.places.length);
    dream.appendChild(wing(api, board, 0));
    var column = api.el("div", "places");
    column.setAttribute("role", "group");
    column.setAttribute("aria-label", "The dream, from first to last");
    board.places.forEach(function (place, p) {
      var marked = marks.a === p || marks.b === p;
      var b = api.el("button", "place" + (place.partner !== null ? " joined side-" + place.side : "") + (picked === p ? " held" : "") + (marked ? " mark" : ""));
      b.type = "button";
      b.dataset.key = "place-" + p;
      b.dataset.place = p;
      b.setAttribute("aria-pressed", String(picked === p));
      b.setAttribute("aria-label", "Place " + (p + 1) + ", " + place.sign +
        (place.partner === null ? ", no thread" : ", joined to place " + (place.partner + 1) + " on the " + (place.side ? "deep" : "waking") + " side") +
        (marked ? ", suggested" : ""));
      b.appendChild(api.el("span", "place-number", String(p + 1)));
      b.appendChild(glyph(api, place.sign));
      b.appendChild(api.el("span", "place-name", place.sign));
      b.addEventListener("click", function () { press(board, api, p); });
      column.appendChild(b);
    });
    column.addEventListener("keydown", function (event) {
      var step = { ArrowUp: -1, ArrowDown: 1 }[event.key];
      if (!step || event.target.dataset.place === undefined) return;
      event.preventDefault();
      var next = column.querySelector('[data-place="' + (+event.target.dataset.place + step) + '"]');
      if (next) next.focus();
    });
    dream.appendChild(column);
    dream.appendChild(wing(api, board, 1));
    holder.appendChild(dream);

    var list = api.el("ul", "knot-list note");
    board.knots.forEach(function (k) { list.appendChild(api.el("li", null, "Knot on the " + (k[0] ? "deep" : "waking") + " side, between places " + (k[1] + 1) + " and " + (k[1] + 2) + ".")); });
    holder.appendChild(list);
  }

  window.NoyvjHealer.start({
    slug: "healer-dreams",
    modules: ["threads.py", "levels.py", "rules.py"],
    words: { done: "Asleep:", locked: "Still restless" },
    draw: draw,
    key: function (event, api) {
      if (event.key.toLowerCase() !== "s") return false;
      chooseSide(api, 1 - side);
      return true;
    },
    tutorial: [
      { title: "A restless sleeper", text: "Join every dream sign to its twin with threads that never cross. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Pick a side", text: "Choose the waking side or the deep side, then tap a sign and its twin." },
      { selector: "#board", title: "Knots", text: "A dashed line is a knot: no thread on that side may pass it. Tap a joined sign to move or cut its thread." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one thread, then the whole dream. Only when you ask." },
      { title: "Begin", text: "Start with the ferry child. Your work is saved as you go." }
    ]
  });
})();
