/* Drying Loft: draws the loft from the side (window on the left, vent in the floor) and the basket of herbs. Glue only: light, air and content
 * are the engine's answer (loft.py). */
(function () {
  "use strict";
  var chosen = null, lastLevel = null;
  var COLOURS = ["#4f7a3f", "#7a6a34", "#3f7266", "#6d5a86", "#8a5638", "#526b8a", "#7c4d5c", "#5d7a58", "#806d2f", "#44708a"];

  function press(board, api, spot) {
    var there = board.cells[spot].herb;
    if (chosen === null) {
      if (there === null) { api.toast("Choose a herb from the basket first."); api.announce("Choose a herb first."); return; }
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
    var loft = api.el("div", "loft");
    loft.setAttribute("role", "group");
    loft.setAttribute("aria-label", "The drying loft: window on the left, vent in the floor");
    loft.style.setProperty("--cols", board.cols);
    for (var r = 0; r < board.rows; r++) {
      loft.appendChild(api.el("span", "window", "\u2600 " + board.window[r]));
      for (var c = 0; c < board.cols; c++) {
        var spot = r * board.cols + c, cell = board.cells[spot];
        var herb = cell.herb === null ? null : board.herbs[cell.herb];
        var b = api.el("button", "hook" + (herb ? " full" : "") + (cell.beam ? " beam" : "") + (marks.spot === spot ? " mark" : ""));
        b.type = "button";
        b.dataset.key = "hook-" + spot;
        b.dataset.spot = spot;
        var numbers = "light " + cell.light + ", air " + cell.air;
        var mood = herb ? (herb.troubles.length ? herb.troubles.join(" and ") : "content") : "";
        b.setAttribute("aria-label", "Row " + (r + 1) + ", column " + (c + 1) + ", " + numbers + ", " +
          (cell.beam ? "a beam" : herb ? herb.name + ", " + mood : "empty") + (marks.spot === spot ? ", suggested hook" : ""));
        if (cell.beam) {
          b.disabled = true;
          b.appendChild(api.el("span", null, "beam"));
        } else if (herb) {
          b.style.background = COLOURS[herb.id % COLOURS.length];
          b.appendChild(api.el("span", "herb-name", herb.name));
          b.appendChild(api.el("span", "herb-mood", (herb.troubles.length ? "\u2715 " : "\u2713 ") + "\u2600" + cell.light + " \u224b" + cell.air));
          if (herb.troubles.length) b.classList.add("unhappy");
        } else {
          b.appendChild(api.el("span", "numbers", "\u2600" + cell.light + " \u224b" + cell.air));
        }
        (function (at) { b.addEventListener("click", function () { press(board, api, at); }); })(spot);
        loft.appendChild(b);
      }
    }
    loft.appendChild(api.el("span", "window", "vent"));
    board.vent.forEach(function (v) { loft.appendChild(api.el("span", "vent", "\u224b " + v)); });
    loft.addEventListener("keydown", function (event) {
      var step = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -board.cols, ArrowDown: board.cols }[event.key];
      if (!step || event.target.dataset.spot === undefined) return;
      event.preventDefault();
      var at = +event.target.dataset.spot + step;
      var next = loft.querySelector('[data-spot="' + at + '"]');
      while (next && next.disabled) { at += step; next = loft.querySelector('[data-spot="' + at + '"]'); }
      if (next) next.focus();
    });
    holder.appendChild(loft);

    var basket = api.el("div", "basket");
    basket.setAttribute("role", "group");
    basket.setAttribute("aria-label", "The herbs and what each one likes");
    board.herbs.forEach(function (herb) {
      var b = api.el("button", "bundle" + (marks.item === herb.id ? " mark" : "") + (herb.at !== null ? " hung" : ""));
      b.type = "button";
      b.dataset.key = "item-" + herb.id;
      b.dataset.item = herb.id;
      b.setAttribute("aria-pressed", String(chosen === herb.id));
      var swatch = api.el("span", "swatch");
      swatch.style.background = COLOURS[herb.id % COLOURS.length];
      swatch.setAttribute("aria-hidden", "true");
      b.appendChild(swatch);
      b.appendChild(api.el("strong", null, herb.name));
      var state = herb.at === null ? "" : herb.troubles.length ? ". Hung: \u2715 " + herb.troubles.join(", ") : ". Hung: \u2713 content";
      b.appendChild(api.el("span", "facts", " wants " + herb.wants + "; shades " + herb.shade + ", blocks " + herb.bulk + (herb.strong ? "; strong smell" : "") + state));
      b.addEventListener("click", function () {
        if (herb.at !== null) { chosen = null; api.move({ do: "lift", item: herb.id }); return; }
        chosen = chosen === herb.id ? null : herb.id;
        api.redraw();
      });
      basket.appendChild(b);
    });
    holder.appendChild(basket);
  }

  window.NoyvjHealer.start({
    slug: "healer-drying",
    modules: ["loft.py", "levels.py", "rules.py"],
    words: { done: "Dried:", locked: "An empty nail" },
    draw: draw,
    tutorial: [
      { title: "A bare loft", text: "Hang every bundle where it gets the light and air it likes. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Hang a herb", text: "Tap a herb below, then an empty hook. Tap it again to take it down." },
      { selector: "#board", title: "Light and air", text: "Light comes in from the left and each bundle shades what is behind it. Air rises from the floor." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one herb's hook, then the whole loft. Only when you ask." },
      { title: "Begin", text: "Start with the first rafter. Your work is saved as you go." }
    ]
  });
})();
