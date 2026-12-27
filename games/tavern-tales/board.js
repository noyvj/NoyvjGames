/* Three Tellings: draws the story cards and the tellers. Glue only: whether a telling fits is the engine's answer (telling.py). */
(function () {
  "use strict";
  var chosen = null, lastLevel = null;

  function shift(api, card, to) {
    chosen = null;
    var done = api.move({ do: "shift", card: card, to: to });
    if (!done || !done.ok) api.redraw();
  }

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {};
    if (view.level.id !== lastLevel) { lastLevel = view.level.id; chosen = null; }
    var list = api.el("ol", "cards");
    list.setAttribute("aria-label", "What happened, first at the top");
    board.order.forEach(function (card, place) {
      var li = api.el("li", "card-row");
      var b = api.el("button", "story-card" + (chosen === card ? " picked" : "") + (marks.card === card || marks.place === place ? " mark" : ""));
      b.type = "button";
      b.dataset.key = "card-" + card;
      b.dataset.card = card;
      b.setAttribute("aria-pressed", String(chosen === card));
      b.setAttribute("aria-label", "Place " + (place + 1) + ": " + board.events[card] + (chosen === card ? ", picked up" : ""));
      b.appendChild(api.el("span", "place", String(place + 1)));
      b.appendChild(api.el("span", "what", board.events[card]));
      b.addEventListener("click", function () {
        if (chosen === null) { chosen = card; api.redraw(); }
        else if (chosen === card) { chosen = null; api.redraw(); }
        else shift(api, chosen, place);
      });
      li.appendChild(b);
      [["\u25b2", -1, "earlier"], ["\u25bc", 1, "later"]].forEach(function (way) {
        var a = api.el("button", "nudge-button", way[0]);
        a.type = "button";
        a.dataset.key = way[2] + "-" + card;
        a.setAttribute("aria-label", "Move '" + board.events[card] + "' one place " + way[2]);
        a.disabled = place + way[1] < 0 || place + way[1] >= board.order.length;
        a.addEventListener("click", function () { shift(api, card, place + way[1]); });
        li.appendChild(a);
      });
      list.appendChild(li);
    });
    list.addEventListener("keydown", function (event) {
      var step = { ArrowUp: -1, ArrowDown: 1 }[event.key], from = event.target.closest("[data-card]");
      if (!step || !from) return;
      event.preventDefault();
      var cards = Array.prototype.slice.call(list.querySelectorAll("[data-card]"));
      var next = cards[cards.indexOf(from) + step];
      if (next) next.focus();
    });
    holder.appendChild(list);

    holder.appendChild(api.el("h3", "tellers-heading", "The tellings"));
    var tellers = api.el("div", "tellers");
    board.tellers.forEach(function (teller) {
      var box = api.el("section", "teller " + (teller.fits ? "fits" : "off"));
      box.appendChild(api.el("p", "teller-habit", teller.name + " " + teller.habit));
      var said = api.el("ol", "said");
      teller.told.forEach(function (e) { said.appendChild(api.el("li", null, board.events[e])); });
      box.appendChild(said);
      box.appendChild(api.el("p", "teller-state", teller.fits ? "\u2713 fits your order" : "\u2715 does not fit yet"));
      tellers.appendChild(box);
    });
    holder.appendChild(tellers);
  }

  window.NoyvjTavern.start({
    slug: "tavern-tales",
    modules: ["telling.py", "levels.py", "rules.py"],
    words: { done: "Written down:", locked: "Still to be told" },
    draw: draw,
    tutorial: [
      { title: "Who remembers right?", text: "Put the evening in order from what the tellers say. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Move the cards", text: "Tap a card, then tap where it belongs. The arrows move it one place." },
      { selector: "#board", title: "Habits", text: "Each teller has a habit: some go backwards, some mix up a pair. A mark shows whether their telling fits." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing. Clear deals the cards as they first lay." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one place, then the whole story. Only when you ask." },
      { title: "Begin", text: "Start with the loose goat. Your work is saved as you go." }
    ]
  });
})();
