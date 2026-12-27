/* The Long Table: draws the table, the guests and the house lines. Glue only: whether a rule or wish is kept is the engine's answer (seats.py). */
(function () {
  "use strict";
  var chosen = null, lastLevel = null;
  var MARK = { kept: "\u2713 kept", broken: "\u2715 broken", open: "\u2022 open" };

  function press(board, api, seat) {
    var there = board.seats[seat];
    if (chosen === null || there === chosen) {
      if (there === null) { api.toast("Choose a guest first."); api.announce("Choose a guest first."); return; }
      var lifted = api.move({ do: "lift", seat: seat });
      if (lifted && lifted.ok) { chosen = there; api.redraw(); }
      return;
    }
    var placing = chosen;
    chosen = null;
    var done = api.move({ do: "put", guest: placing, seat: seat });
    if (!done || !done.ok) { chosen = placing; api.redraw(); }
  }

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {}, k = board.per_side;
    if (view.level.id !== lastLevel) { lastLevel = view.level.id; chosen = null; }
    var ends = api.el("div", "ends");
    ends.appendChild(api.el("span", "end-hearth", "\u2190 Hearth"));
    ends.appendChild(api.el("span", "end-note", "Window side above, wall side below"));
    ends.appendChild(api.el("span", "end-door", "Door \u2192"));
    holder.appendChild(ends);

    var table = api.el("div", "long-table" + (board.heads ? " with-heads" : ""));
    table.style.setProperty("--per-side", k);
    table.setAttribute("role", "group");
    table.setAttribute("aria-label", "The table, hearth end on the left");
    var buttons = [];
    function seat(index, row, column, span) {
      var guest = board.seats[index];
      var b = api.el("button", "seat" + (marks.seat === index ? " mark" : "") + (guest === null ? " empty" : ""));
      b.type = "button";
      b.dataset.key = "seat-" + index;
      b.dataset.seat = index;
      b.style.gridRow = row + (span ? " / span " + span : "");
      b.style.gridColumn = column;
      b.textContent = guest === null ? "+" : board.guests[guest].name;
      b.setAttribute("aria-label", "Seat: " + board.names[index] + ", " + (guest === null ? "empty" : board.guests[guest].name) +
        (marks.seat === index ? ", suggested" : ""));
      b.addEventListener("click", function () { press(board, api, index); });
      buttons[index] = b;
      table.appendChild(b);
    }
    var shift = board.heads ? 2 : 1, i;
    for (i = 0; i < k; i++) seat(i, 1, i + shift);
    var boards = api.el("div", "tabletop");
    boards.style.gridColumn = shift + " / span " + k;
    boards.setAttribute("aria-hidden", "true");
    table.appendChild(boards);
    for (i = 0; i < k; i++) seat(k + i, 3, i + shift);
    if (board.heads) { seat(2 * k, 1, 1, 3); seat(2 * k + 1, 1, k + 2, 3); }
    table.addEventListener("keydown", function (event) {
      var from = event.target.closest("[data-seat]");
      if (!from) return;
      var at = +from.dataset.seat, to = null;
      if (event.key === "ArrowRight") to = at >= 2 * k ? (at === 2 * k ? 0 : null) : (at % k === k - 1 ? (board.heads ? 2 * k + 1 : null) : at + 1);
      else if (event.key === "ArrowLeft") to = at >= 2 * k ? (at === 2 * k + 1 ? k - 1 : null) : (at % k === 0 ? (board.heads ? 2 * k : null) : at - 1);
      else if (event.key === "ArrowDown") to = at < k ? at + k : null;
      else if (event.key === "ArrowUp") to = at >= k && at < 2 * k ? at - k : null;
      else return;
      event.preventDefault();
      if (to !== null && buttons[to]) buttons[to].focus();
    });
    holder.appendChild(table);

    var tray = api.el("div", "guests");
    tray.setAttribute("role", "group");
    tray.setAttribute("aria-label", "The guests");
    board.guests.forEach(function (guest, g) {
      var seated = board.seats.indexOf(g);
      var b = api.el("button", "guest" + (marks.guest === g ? " mark" : "") + (seated >= 0 ? " placed" : ""));
      b.type = "button";
      b.dataset.key = "guest-" + g;
      b.dataset.guest = g;
      b.setAttribute("aria-pressed", String(chosen === g));
      b.appendChild(api.el("strong", null, guest.name));
      b.appendChild(api.el("span", null, guest.about + (seated >= 0 ? " (seated)" : "")));
      b.addEventListener("click", function () { chosen = chosen === g ? null : g; api.redraw(); });
      tray.appendChild(b);
    });
    holder.appendChild(tray);

    [[true, "House rules"], [false, "Wishes"]].forEach(function (part) {
      holder.appendChild(api.el("h3", "notes-heading", part[1]));
      var list = api.el("ul", "notes");
      board.lines.filter(function (line) { return line.must === part[0]; }).forEach(function (line) {
        var li = api.el("li", line.state);
        li.appendChild(api.el("span", "note-state", part[0] ? MARK[line.state] : line.state === "kept" ? "\u2605 granted" : line.state === "broken" ? "\u2715 not yet" : "\u2022 open"));
        li.appendChild(api.el("span", null, " " + line.words));
        list.appendChild(li);
      });
      holder.appendChild(list);
    });
  }

  window.NoyvjTavern.start({
    slug: "tavern-seating",
    modules: ["seats.py", "levels.py", "rules.py"],
    words: { done: "Served:", locked: "Not yet served" },
    draw: draw,
    tutorial: [
      { title: "Supper time", text: "Seat every guest at the long table. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Pick and seat", text: "Tap a guest, then a seat. Tap a taken seat to lift that guest." },
      { selector: "#board", title: "Rules and wishes", text: "Rules must all hold. Wishes are extra, and the happiest seating grants as many as it can." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one seat, then the whole table. Only when you ask." },
      { title: "Begin", text: "Start with a rainy Monday. Your work is saved as you go." }
    ]
  });
})();
