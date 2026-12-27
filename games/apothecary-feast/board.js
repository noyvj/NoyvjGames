/* Feast Plan: draws the guests, the courses and the rules of the night. Glue only: who is pleased and which rules are kept is the engine's answer (table.py). */
(function () {
  "use strict";
  var MARK = { kept: "\u2713 kept", broken: "\u2715 broken", open: "\u2022 open" };

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {};
    var guests = api.el("ul", "guests");
    guests.setAttribute("aria-label", "Guests");
    board.guests.forEach(function (g) {
      var li = api.el("li", g.upset ? "upset" : g.pleased >= board.need ? "happy" : "");
      li.appendChild(api.el("strong", null, g.name));
      li.appendChild(api.el("span", null, "Likes " + g.likes.join(" and ") + "."));
      li.appendChild(api.el("span", null, g.avoids.length ? "Avoids " + g.avoids.join(" and ") + "." : "Eats anything."));
      li.appendChild(api.el("span", "guest-mood", g.upset ? "\u2715 something they avoid" : (g.pleased >= board.need ? "\u2713 " : "") + g.pleased + " of " + board.need + " liked"));
      guests.appendChild(li);
    });
    holder.appendChild(guests);
    holder.appendChild(api.el("p", "note", "Table joy " + board.joy + "." + (board.purse === null ? "" : " Cost " + board.cost + " of " + board.purse + " coins.")));

    board.courses.forEach(function (course, c) {
      var box = api.el("div", "course");
      box.setAttribute("role", "group");
      box.setAttribute("aria-label", course.name);
      box.appendChild(api.el("h3", null, course.name));
      var row = api.el("div", "dishes");
      course.dishes.forEach(function (dish, d) {
        var marked = marks.course === c && marks.dish === d;
        var b = api.el("button", "dish" + (marked ? " mark" : ""));
        b.type = "button";
        b.dataset.key = "dish-" + c + "-" + d;
        b.dataset.course = c;
        b.dataset.dish = d;
        b.setAttribute("aria-pressed", String(dish.served));
        b.appendChild(api.el("strong", null, (dish.served ? "\u25cf " : "") + dish.name));
        b.appendChild(api.el("span", null, "has " + dish.foods.join(", ") + (board.purse === null ? "" : "; " + dish.cost + " coin" + (dish.cost === 1 ? "" : "s")) + (marked ? " (suggested)" : "")));
        b.addEventListener("click", function () { api.move(dish.served ? { do: "remove", course: c } : { do: "serve", course: c, dish: d }); });
        row.appendChild(b);
      });
      box.appendChild(row);
      holder.appendChild(box);
    });

    holder.appendChild(api.el("h3", "rules-heading", "Tonight's rules"));
    var list = api.el("ul", "feast-rules");
    board.rules.forEach(function (rule) {
      var li = api.el("li", rule.state);
      li.appendChild(api.el("span", "rule-state", MARK[rule.state]));
      li.appendChild(api.el("span", null, " " + rule.words));
      list.appendChild(li);
    });
    holder.appendChild(list);
  }

  window.NoyvjApothecary.start({
    slug: "apothecary-feast",
    modules: ["table.py", "levels.py", "rules.py"],
    words: { done: "Left on the table:", locked: "Not yet given" },
    draw: draw,
    tutorial: [
      { title: "Supper for the town", text: "Choose a dish for each course so the guests are glad. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Guests and dishes", text: "Each guest says what they love and what they avoid. Tap a dish to serve it." },
      { selector: "#board", title: "The rules", text: "Each rule shows whether it is kept. The pleased guests leave a keepsake." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one dish, then a whole menu. Only when you ask." },
      { title: "Begin", text: "Start with bread with Bram. Your work is saved as you go." }
    ]
  });
})();
