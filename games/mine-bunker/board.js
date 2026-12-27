/* Sealed Doors: draws the four kinds of lock. Glue only: every judgement is the engine's answer (rules.py, locks.py). */
(function () {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";
  var picked = null, pickedDoor = "";
  var SHAPE_PATHS = {
    circle: "M16 4 A12 12 0 1 0 16.1 4 Z", triangle: "M16 4 L29 27 H3 Z", square: "M6 6 H26 V26 H6 Z",
    star: "M16 3 L19.5 12 L29 12.5 L21.5 18.5 L24 28 L16 22.5 L8 28 L10.5 18.5 L3 12.5 L12.5 12 Z",
    moon: "M21 4 A13 13 0 1 0 28 22 A10 10 0 0 1 21 4 Z", drop: "M16 3 C24 14 26 17 26 20 A10 9.5 0 0 1 6 20 C6 17 8 14 16 3 Z",
    cross: "M12 4 H20 V12 H28 V20 H20 V28 H12 V20 H4 V12 H12 Z", ring: "M16 4 A12 12 0 1 0 16.1 4 Z M16 10 A6 6 0 1 1 15.9 10 Z"
  };

  function node(tag, attrs, parent) {
    var n = document.createElementNS(NS, tag);
    Object.keys(attrs).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    if (parent) parent.appendChild(n);
    return n;
  }
  function shape(name) {
    var root = node("svg", { viewBox: "0 0 32 32", "aria-hidden": "true", focusable: "false", "class": "lock-shape" });
    node("path", { d: SHAPE_PATHS[name], "fill-rule": "evenodd" }, root);
    return root;
  }
  /* The door itself: a wheel on a slab that stands ajar once the lock gives. */
  function door(open) {
    var root = node("svg", { viewBox: "0 0 120 90", role: "img", "class": "door" + (open ? " open" : ""), "aria-label": open ? "The door stands open" : "The door is sealed" });
    node("rect", { x: 20, y: 6, width: 80, height: 80, rx: 8, "class": "frame" }, root);
    node("rect", { x: 28, y: 14, width: 64, height: 72, "class": "beyond" }, root);
    var slab = node("g", { transform: open ? "translate(28 14) scale(0.28 1) translate(-28 -14)" : "" }, root);
    node("rect", { x: 28, y: 14, width: 64, height: 72, rx: 3, "class": "slab" }, slab);
    node("path", { d: "M60 36 V64 M46 50 H74 M50 40 L70 60 M70 40 L50 60", "class": "spoke" }, slab);
    node("circle", { cx: 60, cy: 50, r: 14, "class": "wheel" }, slab);
    return root;
  }
  function button(api, key, label, text, onPress, cls) {
    var b = api.el("button", cls || null, text);
    b.type = "button";
    b.dataset.key = key;
    if (label) b.setAttribute("aria-label", label);
    b.addEventListener("click", onPress);
    return b;
  }
  function tryButton(api, holder) {
    var b = button(api, "try", null, "Try the door (T)", function () { api.move({ do: "try" }); }, "primary");
    b.id = "try-button";
    holder.appendChild(b);
  }

  var draws = {
    code: function (holder, board, api) {
      var list = api.el("ol", "tries");
      list.setAttribute("aria-label", "Earlier tries");
      board.clues.forEach(function (clue, n) {
        var li = api.el("li");
        li.setAttribute("aria-label", "Try " + (n + 1) + ": " + clue.shapes.join(", ") + ". " + clue.place + " in the right place, " + clue.other + " in the wrong place.");
        var row = api.el("span", "try-shapes");
        clue.shapes.forEach(function (s) { row.appendChild(shape(s)); });
        li.appendChild(row);
        li.appendChild(api.el("span", "try-words", clue.place + " in place · " + clue.other + " misplaced"));
        list.appendChild(li);
      });
      holder.appendChild(list);
      var dials = api.el("div", "dials");
      board.dials.forEach(function (value, i) {
        var name = board.shapes[value];
        var b = button(api, "dial-" + i, "Place " + (i + 1) + ", " + name + ". Press for the next shape", "",
          function () { api.move({ do: "dial", i: i, by: 1 }); }, "shape-dial" + (board.marks.dial === i ? " suggested" : ""));
        b.appendChild(shape(name));
        b.appendChild(api.el("span", "dial-word", name));
        b.addEventListener("contextmenu", function (event) { event.preventDefault(); api.move({ do: "dial", i: i, by: -1 }); });
        dials.appendChild(b);
      });
      holder.appendChild(dials);
      tryButton(api, holder);
    },
    order: function (holder, board, api) {
      var list = api.el("ul", "notes");
      board.notes.forEach(function (t) { list.appendChild(api.el("li", null, t)); });
      holder.appendChild(list);
      holder.appendChild(api.el("p", "note", "Tap one place, then another, to swap them."));
      var shelf = api.el("div", "dials");
      board.items.forEach(function (name, i) {
        var b = button(api, "place-" + i, "Place " + (i + 1) + ": " + name + (picked === i ? ", picked" : ""), "", function () {
          if (picked === null) { picked = i; api.redraw(); api.announce(name + " picked. Now pick the place to swap with."); }
          else if (picked === i) { picked = null; api.redraw(); }
          else { var from = picked; picked = null; api.move({ do: "swap", i: from, j: i }); }
        }, "shelf-item" + (board.marks.dial === i ? " suggested" : ""));
        b.setAttribute("aria-pressed", String(picked === i));
        b.appendChild(api.el("span", "dial-word", String(i + 1)));
        b.appendChild(api.el("strong", null, name));
        shelf.appendChild(b);
      });
      holder.appendChild(shelf);
      tryButton(api, holder);
    },
    sequence: function (holder, board, api) {
      var plates = api.el("ol", "plates");
      plates.setAttribute("aria-label", "Number plates");
      board.terms.forEach(function (t) { plates.appendChild(api.el("li", null, String(t))); });
      plates.appendChild(api.el("li", "missing", "?"));
      plates.appendChild(api.el("li", "missing", "?"));
      holder.appendChild(plates);
      board.dials.forEach(function (value, i) {
        var group = api.el("div", "stepper" + (board.marks.dial === i ? " suggested" : ""));
        group.setAttribute("role", "group");
        group.setAttribute("aria-label", (i === 0 ? "First" : "Second") + " missing plate, set to " + value);
        group.appendChild(api.el("p", "stepper-value", (i === 0 ? "First missing plate: " : "Second missing plate: ") + value));
        [-100, -10, -1, 1, 10, 100].forEach(function (by) {
          group.appendChild(button(api, "step-" + i + "-" + by, (by > 0 ? "Add " : "Take ") + Math.abs(by) + " on plate " + (i + 1), (by > 0 ? "+" : "−") + Math.abs(by),
            function () { api.move({ do: "dial", i: i, by: by }); }));
        });
        holder.appendChild(group);
      });
      tryButton(api, holder);
    },
    lamps: function (holder, board, api) {
      var row = api.el("ul", "lamps");
      row.setAttribute("aria-label", "Lamps");
      board.lamps.forEach(function (on, i) {
        var li = api.el("li", on ? "on" : "off");
        li.appendChild(api.el("strong", null, String(i + 1)));
        li.appendChild(api.el("span", null, on ? "lit" : "dark"));
        row.appendChild(li);
      });
      holder.appendChild(row);
      var bank = api.el("div", "levers");
      board.levers.forEach(function (lever, i) {
        var b = button(api, "lever-" + i, "Lever " + (i + 1) + ", flips lamps " + lever.lamps.join(", ") + (lever.up ? ", up" : ", down"), "",
          function () { api.move({ do: "lever", i: i }); }, "lever" + (lever.up ? " up" : "") + (board.marks.lever === i ? " suggested" : ""));
        b.appendChild(api.el("strong", null, (lever.up ? "▲" : "▼") + " Lever " + (i + 1)));
        b.appendChild(api.el("span", null, "lamps " + lever.lamps.join(" ")));
        bank.appendChild(b);
      });
      holder.appendChild(bank);
    }
  };

  function draw(holder, view, api) {
    var board = view.board;
    if (pickedDoor !== view.level.id) { pickedDoor = view.level.id; picked = null; }
    board.marks = board.marks || {};
    holder.appendChild(door(board.done));
    draws[board.kind](holder, board, api);
  }

  window.NoyvjMine.start({
    slug: "mine-bunker",
    modules: ["locks.py", "levels.py", "rules.py"],
    words: { done: "Opened.", locked: "Still sealed" },
    draw: draw,
    key: function (event, api) {
      if (event.key.toLowerCase() === "t" && document.getElementById("try-button")) { api.move({ do: "try" }); return true; }
      return false;
    },
    tutorial: [
      { title: "The sealed bunker", text: "Every door has a lock you can reason out. Skip any time." },
      { selector: "#board", title: "Four locks", text: "Shape codes, shelf orders, lever banks and number plates. How it works is listed below the doors." },
      { selector: "#board", title: "Try the door", text: "A wrong try costs nothing but the clean record." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one piece, then the answer. Only when you ask." },
      { title: "Begin", text: "Start at the sluice door. Your work is saved as you go." }
    ]
  });
})();
