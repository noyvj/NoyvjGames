/* Stones and Stems: draws the remembrance garden, the basket and the memories. Glue only: whether a memory is kept is the engine's answer (plots.py). */
(function () {
  "use strict";
  var chosen = null, lastLevel = null;
  var MARK = { kept: "\u2713", broken: "\u2715", waiting: "\u2026" };
  var FEATURE = { pond: "pond", bench: "bench", gate: "gate", stump: "stump" };
  var BLOOMS = ["#c9a13c", "#b3607a", "#5f8fb5", "#7a9b4f"];

  function press(board, api, square) {
    var there = board.squares[square].item;
    if (chosen === null) {
      if (there === null) { api.toast("Choose a stone or a plant from the basket first."); api.announce("Choose something first."); return; }
      var lifted = api.move({ do: "lift", item: there });
      if (lifted && lifted.ok) { chosen = there; api.redraw(); }
      return;
    }
    var placing = chosen;
    chosen = null;
    var done = api.move({ do: "place", item: placing, spot: square });
    if (!done || !done.ok) { chosen = placing; api.redraw(); }
  }

  function icon(api, kind, person) {
    var root = api.svg("svg", { viewBox: "0 0 32 32", "aria-hidden": "true", focusable: "false", "class": "garden-icon" });
    if (kind === "stone") {
      api.svg("path", { d: "M7 29 V14 Q7 4 16 4 Q25 4 25 14 V29 Z", fill: "#aab4b0", stroke: "#4c5754", "stroke-width": 1.5 }, root);
      api.svg("path", { d: "M12 13 h8 M12 18 h8", stroke: "#4c5754", "stroke-width": 2 }, root);
    } else {
      api.svg("path", { d: "M16 30 V16 M16 24 q-7 0-9-5 q7-1 9 5 M16 21 q7 0 9-5 q-7-1-9 5", stroke: "#8fce84", "stroke-width": 2.5, fill: "none" }, root);
      for (var i = 0; i < 5; i++) {
        var a = i * Math.PI * 2 / 5;
        api.svg("circle", { cx: 16 + 4.5 * Math.cos(a), cy: 10 + 4.5 * Math.sin(a), r: 3.6, fill: BLOOMS[person % BLOOMS.length] }, root);
      }
      api.svg("circle", { cx: 16, cy: 10, r: 2.6, fill: "#fff1c9" }, root);
    }
    return root;
  }

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {};
    if (view.level.id !== lastLevel) { lastLevel = view.level.id; chosen = null; }
    var people = api.el("ul", "people story-text");
    board.people.forEach(function (p) { people.appendChild(api.el("li", null, p.name + ", " + p.memory + ".")); });
    holder.appendChild(people);
    holder.appendChild(api.el("p", "note compass", "\u2191 north wall"));
    var garden = api.el("div", "garden");
    garden.setAttribute("role", "group");
    garden.setAttribute("aria-label", "The remembrance garden, north at the top");
    garden.style.setProperty("--cols", board.cols);
    board.squares.forEach(function (cell, square) {
      var r = Math.floor(square / board.cols), c = square % board.cols;
      var item = cell.item === null ? null : board.items[cell.item];
      var b = api.el("button", "plot" + (cell.feature ? " feature " + cell.feature : "") + (item ? " full" : "") + (marks.spot === square ? " mark" : ""));
      b.type = "button";
      b.dataset.key = "plot-" + square;
      b.dataset.spot = square;
      b.setAttribute("aria-label", "Row " + (r + 1) + ", column " + (c + 1) + ", " + (cell.feature ? "the " + FEATURE[cell.feature] : item ? item.name : "empty") +
        (marks.spot === square ? ", suggested square" : ""));
      if (cell.feature) {
        b.disabled = true;
        b.appendChild(api.el("span", "plot-name", FEATURE[cell.feature]));
      } else if (item) {
        b.appendChild(icon(api, item.kind, Math.floor(item.id / 2)));
        b.appendChild(api.el("span", "plot-name", board.people[Math.floor(item.id / 2)].name));
      }
      b.addEventListener("click", function () { press(board, api, square); });
      garden.appendChild(b);
    });
    garden.addEventListener("keydown", function (event) {
      var step = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -board.cols, ArrowDown: board.cols }[event.key];
      if (!step || event.target.dataset.spot === undefined) return;
      event.preventDefault();
      var at = +event.target.dataset.spot + step;
      var next = garden.querySelector('[data-spot="' + at + '"]');
      while (next && next.disabled) { at += step; next = garden.querySelector('[data-spot="' + at + '"]'); }
      if (next) next.focus();
    });
    holder.appendChild(garden);

    var basket = api.el("div", "basket");
    basket.setAttribute("role", "group");
    basket.setAttribute("aria-label", "Stones and plants to set");
    board.items.forEach(function (item) {
      var b = api.el("button", "thing" + (marks.item === item.id ? " mark" : "") + (item.at !== null ? " placed" : ""));
      b.type = "button";
      b.dataset.key = "item-" + item.id;
      b.dataset.item = item.id;
      b.setAttribute("aria-pressed", String(chosen === item.id));
      b.appendChild(icon(api, item.kind, Math.floor(item.id / 2)));
      b.appendChild(api.el("span", null, item.name + (item.at !== null ? " (set)" : "")));
      b.addEventListener("click", function () {
        if (item.at !== null) { chosen = null; api.move({ do: "lift", item: item.id }); return; }
        chosen = chosen === item.id ? null : item.id;
        api.redraw();
      });
      basket.appendChild(b);
    });
    holder.appendChild(basket);

    var list = api.el("ul", "memories");
    list.setAttribute("aria-label", "The memories");
    board.clues.forEach(function (clue) {
      var li = api.el("li", "memory " + clue.state);
      var tick = api.el("span", "tick", MARK[clue.state]);
      tick.setAttribute("aria-hidden", "true");
      li.appendChild(tick);
      li.appendChild(api.el("span", null, clue.text));
      li.appendChild(api.el("span", "sr-only", " (" + clue.state + ")"));
      list.appendChild(li);
    });
    holder.appendChild(list);
  }

  window.NoyvjHealer.start({
    slug: "healer-garden",
    modules: ["plots.py", "levels.py", "rules.py"],
    words: { done: "Remembered:", locked: "Still quiet" },
    draw: draw,
    tutorial: [
      { title: "A quiet garden", text: "Set each stone and plant the way the memories say. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Set and take back", text: "Tap a stone or plant in the basket, then a square. Tap it in the garden to take it back." },
      { selector: "#board", title: "Memories", text: "A tick is kept, a cross is not, dots are waiting. North is the top of the garden." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one square, then the whole garden. Only when you ask." },
      { title: "Begin", text: "Start with the bee bench. Your work is saved as you go." }
    ]
  });
})();
