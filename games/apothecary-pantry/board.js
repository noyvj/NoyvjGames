/* Pantry Fit: draws the shelves with their reach numbers and the basket of things to put away. Glue only: fitting and rules are the engine's answer (pack.py). */
(function () {
  "use strict";
  var chosen = null, lastLevel = null;
  var COLOURS = ["#b9772f", "#5d8a4e", "#4f7590", "#8b5e9c", "#a4503f", "#7d7a3a", "#3f7f74", "#9a6a52", "#6a6fa8", "#8f4b6b", "#547a2e", "#a36a1f", "#476d7c"];
  var TAGS = { cool: "keep cool", strong: "strong smell", mild: "mild" };

  function size(item) { return item.w + " wide, " + item.h + " tall"; }

  function press(board, api, spot) {
    var there = board.squares[spot];
    if (chosen === null) {
      if (there === null) { api.toast("Choose something from the basket first."); api.announce("Choose an item first."); return; }
      var lifted = api.move({ do: "lift", item: there });
      if (lifted && lifted.ok) { chosen = there; api.redraw(); }
      return;
    }
    var placing = chosen;
    chosen = null;
    var done = api.move({ do: "place", item: placing, spot: spot });
    if (!done || !done.ok) { chosen = placing; api.redraw(); }
  }

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {};
    if (view.level.id !== lastLevel) { lastLevel = view.level.id; chosen = null; }
    var larder = api.el("div", "larder");
    larder.setAttribute("role", "group");
    larder.setAttribute("aria-label", "The larder shelves");
    larder.style.setProperty("--cols", board.cols);
    for (var r = 0; r < board.rows; r++) {
      var cool = board.cool.indexOf(r) !== -1;
      var label = api.el("span", "reach" + (cool ? " cool" : ""), "reach " + board.reach[r] + (cool ? ", cool" : ""));
      larder.appendChild(label);
      for (var c = 0; c < board.cols; c++) {
        var spot = r * board.cols + c, id = board.squares[spot];
        var item = id === null ? null : board.items[id];
        var b = api.el("button", "square" + (item ? " full" : "") + (cool ? " cool" : "") + (marks.spot === spot ? " mark" : ""));
        b.type = "button";
        b.dataset.key = "square-" + spot;
        b.dataset.spot = spot;
        b.setAttribute("aria-label", "Row " + (r + 1) + ", column " + (c + 1) + ", reach " + board.reach[r] + (cool ? ", cool shelf" : "") + ", " +
          (item ? item.name : "empty") + (marks.spot === spot ? ", suggested corner" : ""));
        if (item) {
          b.style.background = COLOURS[id % COLOURS.length];
          var corner = item.at === spot;
          b.appendChild(api.el("span", "square-name", corner ? item.name : "\u00b7 " + item.name.split(" ")[0]));
          if (c > 0 && board.squares[spot - 1] === id) b.classList.add("join-left");
          if (r > 0 && board.squares[spot - board.cols] === id) b.classList.add("join-up");
        }
        (function (at) { b.addEventListener("click", function () { press(board, api, at); }); })(spot);
        larder.appendChild(b);
      }
    }
    larder.addEventListener("keydown", function (event) {
      var step = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -board.cols, ArrowDown: board.cols }[event.key];
      if (!step || event.target.dataset.spot === undefined) return;
      event.preventDefault();
      var next = larder.querySelector('[data-spot="' + (+event.target.dataset.spot + step) + '"]');
      if (next) next.focus();
    });
    holder.appendChild(larder);
    board.broken.forEach(function (why) { holder.appendChild(api.el("p", "broken", "\u2715 " + why.charAt(0).toUpperCase() + why.slice(1) + ".")); });

    var basket = api.el("div", "basket");
    basket.setAttribute("role", "group");
    basket.setAttribute("aria-label", "The basket and what is stored");
    board.items.forEach(function (item) {
      var b = api.el("button", "thing" + (marks.item === item.id ? " mark" : "") + (item.at !== null ? " placed" : ""));
      b.type = "button";
      b.dataset.key = "item-" + item.id;
      b.dataset.item = item.id;
      b.setAttribute("aria-pressed", String(chosen === item.id));
      var swatch = api.el("span", "swatch");
      swatch.style.background = COLOURS[item.id % COLOURS.length];
      swatch.setAttribute("aria-hidden", "true");
      b.appendChild(swatch);
      b.appendChild(api.el("strong", null, item.name));
      b.appendChild(api.el("span", "thing-facts", " used " + item.uses + " a day, " + size(item) + (item.tag ? ", " + TAGS[item.tag] : "") +
        (item.at !== null ? " (stored, stretch " + item.stretch + ")" : "")));
      b.addEventListener("click", function () {
        if (item.at !== null) { chosen = null; api.move({ do: "lift", item: item.id }); return; }
        chosen = chosen === item.id ? null : item.id;
        api.redraw();
      });
      basket.appendChild(b);
    });
    holder.appendChild(basket);
  }

  window.NoyvjApothecary.start({
    slug: "apothecary-pantry",
    modules: ["pack.py", "levels.py", "rules.py"],
    words: { done: "Put away:", locked: "Still in a muddle" },
    draw: draw,
    tutorial: [
      { title: "A muddled larder", text: "Put the things you use most where the hand falls. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Store things", text: "Tap an item, then the square for its top left corner. Tap it again to take it out." },
      { selector: "#board", title: "Reach numbers", text: "0 is at hand. Cost is uses a day times the easiest row the item covers." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one item's place, then the whole larder. Only when you ask." },
      { title: "Begin", text: "Start with Bram's cupboard. Your work is saved as you go." }
    ]
  });
})();
