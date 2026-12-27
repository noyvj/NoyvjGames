/* Remedy Book: draws the complaint, the keepers' lines, the jars for each part and the pages already written. Glue only: whether a line is kept is the
 * engine's answer (brew.py). */
(function () {
  "use strict";
  var MARK = { waiting: "\u2022 heard", kept: "\u2713 kept", unkept: "\u2715 not kept" };

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {};
    holder.appendChild(api.el("p", "case", board.case));

    var heard = api.el("ul", "heard");
    heard.setAttribute("aria-label", "What the keepers remember");
    board.clues.forEach(function (clue) {
      var li = api.el("li", clue.state);
      li.appendChild(api.el("strong", null, clue.keeper + ": "));
      li.appendChild(api.el("span", null, clue.words + " "));
      li.appendChild(api.el("span", "line-state", MARK[clue.state]));
      heard.appendChild(li);
    });
    holder.appendChild(heard);

    board.slots.forEach(function (slot, s) {
      var box = api.el("div", "part");
      box.setAttribute("role", "group");
      box.setAttribute("aria-label", "The " + slot.name);
      box.appendChild(api.el("h3", null, "The " + slot.name));
      var row = api.el("div", "jars");
      slot.items.forEach(function (item, i) {
        var marked = marks.slot === s && marks.item === i;
        var b = api.el("button", "pick" + (marked ? " mark" : ""));
        b.type = "button";
        b.dataset.key = "pick-" + s + "-" + i;
        b.dataset.slot = s;
        b.dataset.item = i;
        b.setAttribute("aria-pressed", String(item.picked));
        b.appendChild(api.el("strong", null, (item.picked ? "\u25cf " : "") + item.name));
        b.appendChild(api.el("span", null, item.facts + (marked ? " (suggested)" : "")));
        b.addEventListener("click", function () { api.move(item.picked ? { do: "drop", slot: s } : { do: "pick", slot: s, item: i }); });
        row.appendChild(b);
      });
      box.appendChild(row);
      holder.appendChild(box);
    });

    var written = [];
    view.rewards.items.forEach(function (page, i) { if (page.got) written.push([page.name, board.book[i]]); });
    var book = api.el("details", "remedy-book");
    book.open = Boolean(draw.open);
    book.addEventListener("toggle", function () { draw.open = book.open; });
    var summary = api.el("summary", null, "Your Remedy Book (" + written.length + " of " + view.rewards.items.length + " pages)");
    summary.dataset.key = "book";
    book.appendChild(summary);
    var list = api.el("dl");
    written.forEach(function (page) { list.appendChild(api.el("dt", null, page[0])); list.appendChild(api.el("dd", null, page[1])); });
    if (!written.length) book.appendChild(api.el("p", "note", "Nothing written yet. Each brew you find is added here."));
    book.appendChild(list);
    holder.appendChild(book);
  }

  window.NoyvjApothecary.start({
    slug: "apothecary-remedy",
    modules: ["brew.py", "levels.py", "rules.py"],
    words: { done: "Written:", locked: "Blank page" },
    draw: draw,
    tutorial: [
      { title: "A book of small cures", text: "The keepers each remember a piece of every brew. Put the pieces together. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Listen", text: "Each line is a clue. One brew keeps every line." },
      { selector: "#board", title: "Choose", text: "Pick one thing for each part. When all are chosen the brew is tasted and each line is marked." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one part, then the whole brew. Only when you ask." },
      { title: "Begin", text: "Start with the long yawns. Your work is saved as you go." }
    ]
  });
})();
