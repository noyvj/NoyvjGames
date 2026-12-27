/* Catalogue Sort: draws the shelf, the returns cart and the old records. Glue only: whether a record holds is the engine's answer (shelf.py). */
(function () {
  "use strict";
  var chosen = null, lastLevel = null;
  /* One small drawing for each subject, on a 24 by 24 square. */
  var ICONS = {
    bees: "M12 6a5 7 0 1 0 0.1 0z M7 11h10 M7.5 15h9 M9 6 5 3 M15 6l4-3", wells: "M5 21v-8h14v8z M5 13l7-8 7 8 M12 5v8",
    lanterns: "M8 8h8l1 10H7z M10 8V5h4v3 M9 21h6 M12 11v4", moss: "M3 19c2-5 5-5 6-1 1-7 6-7 7 0 1-3 4-3 5 1z",
    knots: "M4 8c8 0 8 8 16 8 M4 16c8 0 8-8 16-8 M12 9.5a2.5 2.5 0 1 0 0.1 0z", salt: "M12 3l7 6-7 12-7-12z M5 9h14 M12 3v18",
    foxes: "M4 5l5 4h6l5-4-1 9-7 7-7-7z M9 13h.1 M15 13h.1", stars: "M12 3l2.5 6 6.5.5-5 4 2 6.5-6-4-6 4 2-6.5-5-4 6.5-.5z",
    bread: "M4 12c0-7 16-7 16 0v7H4z M9 9l1 4 M13 9l1 4", owls: "M5 6l3 2h8l3-2v10a7 6 0 0 1-14 0z M9 11.5a2 2 0 1 0 0.1 0z M15 11.5a2 2 0 1 0 0.1 0z M12 15v2",
    rivers: "M3 8c3-3 6 3 9 0s6 3 9 0 M3 13c3-3 6 3 9 0s6 3 9 0 M3 18c3-3 6 3 9 0s6 3 9 0", seeds: "M12 21v-9 M12 12c-6 0-7-5-7-8 5 0 7 3 7 8z M12 12c0-5 2-8 7-8 0 3-1 8-7 8z"
  };
  var MARK = { holds: "✓ holds", broken: "✗ broken", open: "… open" };

  function icon(subject, api, parent) {
    var s = api.svg("svg", { viewBox: "0 0 24 24", "class": "subject-icon", "aria-hidden": "true", focusable: "false" }, parent);
    api.svg("path", { d: ICONS[subject] || "M5 5h14v14H5z" }, s);
  }

  function describe(book) { return "“" + book.title + "” by " + book.author + ", " + book.colour + ", about " + book.subject; }

  function press(board, api, slot) {
    var there = board.shelf[slot];
    if (chosen === null || there === chosen) {
      if (there === null) { api.toast("Choose a book from the cart first."); api.announce("Choose a book first."); return; }
      var lifted = api.move({ do: "lift", slot: slot });
      if (lifted && lifted.ok) { chosen = there; api.redraw(); }
      return;
    }
    var placing = chosen;
    chosen = null;
    var done = api.move({ do: "shelve", book: placing, slot: slot });
    if (!done || !done.ok) { chosen = placing; api.redraw(); }
  }

  function draw(holder, view, api) {
    var board = view.board;
    if (view.level.id !== lastLevel) { lastLevel = view.level.id; chosen = null; }
    if (chosen !== null && !board.books[chosen]) chosen = null;
    var marks = board.marks || {};

    var shelf = api.el("div", "shelf");
    shelf.style.setProperty("--places", board.shelf.length);
    shelf.setAttribute("role", "group");
    shelf.setAttribute("aria-label", "The shelf, left to right");
    board.shelf.forEach(function (id, slot) {
      var book = id === null ? null : board.books[id];
      var b = api.el("button", "place" + (book ? " spine ink-" + book.colour : " gap") + (marks.slot === slot ? " mark" : ""));
      b.type = "button";
      b.dataset.key = "place-" + slot;
      b.dataset.place = slot;
      b.setAttribute("aria-label", "Place " + (slot + 1) + ", " + (book ? describe(book) : "empty") + (marks.slot === slot ? ", suggested" : ""));
      if (book) {
        b.appendChild(api.el("span", "spine-colour", book.colour));
        b.appendChild(api.el("span", "spine-title", book.title));
        icon(book.subject, api, b);
      }
      b.appendChild(api.el("span", "place-number", String(slot + 1)));
      b.addEventListener("click", function () { press(board, api, slot); });
      shelf.appendChild(b);
    });
    shelf.addEventListener("keydown", function (event) {
      var d = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
      if (!d || event.target.dataset.place === undefined) return;
      var next = shelf.querySelector('[data-place="' + (+event.target.dataset.place + d) + '"]');
      if (next) { event.preventDefault(); next.focus(); }
    });
    holder.appendChild(shelf);

    var cart = api.el("div", "tray cart");
    cart.setAttribute("role", "group");
    cart.setAttribute("aria-label", "Books in the returns cart");
    board.books.forEach(function (book) {
      var b = api.el("button", "card" + (book.placed ? " used" : ""));
      b.type = "button";
      b.dataset.key = "book-" + book.id;
      b.dataset.book = book.id;
      b.setAttribute("aria-pressed", String(chosen === book.id));
      b.setAttribute("aria-label", (book.id + 1) + ": " + describe(book) + (book.placed ? ", on the shelf" : ""));
      var head = api.el("span", "card-head");
      head.appendChild(api.el("span", "swatch ink-" + book.colour));
      icon(book.subject, api, head);
      head.appendChild(api.el("strong", null, (book.id + 1) + ". " + book.title));
      b.appendChild(head);
      b.appendChild(api.el("span", "card-line", "by " + book.author));
      b.appendChild(api.el("span", "card-line", book.colour + ", about " + book.subject + (book.placed ? " (shelved)" : "")));
      b.addEventListener("click", function () { chosen = chosen === book.id ? null : book.id; api.redraw(); });
      cart.appendChild(b);
    });
    holder.appendChild(cart);

    holder.appendChild(api.el("h3", null, "The records"));
    var list = api.el("ol", "records");
    board.records.forEach(function (record) {
      var li = api.el("li", "record " + record.state);
      li.appendChild(api.el("span", "record-text", record.text));
      li.appendChild(api.el("span", "record-state", MARK[record.state]));
      list.appendChild(li);
    });
    holder.appendChild(list);
  }

  window.NoyvjLibrary.start({
    slug: "library-catalogue",
    modules: ["shelf.py", "levels.py", "rules.py"],
    words: { done: "Catalogued.", locked: "Not yet catalogued" },
    draw: draw,
    key: function (event, api) {
      var view = api.view(), n = Number(event.key);
      if (!n || !view.board.books[n - 1]) return false;
      chosen = chosen === n - 1 ? null : n - 1;
      api.redraw();
      api.announce(chosen === null ? "Book put down." : "Chosen: " + view.board.books[n - 1].title + ".");
      return true;
    },
    tutorial: [
      { title: "The librarian's returns", text: "Shelve the returned books in the one order the old records describe. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Choose and place", text: "Tap a book in the cart, then tap a place on the shelf. Tap a shelved book to take it back." },
      { selector: "#board", title: "The records", text: "Each record says something about titles, authors, colours or subjects. Its mark shows whether it holds, is broken or is still open." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one marked place, then the whole order. Only when you ask." },
      { title: "Begin", text: "Start with the returns cart. Your work is saved as you go." }
    ]
  });
})();
