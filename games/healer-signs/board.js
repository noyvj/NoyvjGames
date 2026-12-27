/* Fog Casebook: draws the visitor's card and the casebook. Glue only: how signs add up is the engine's answer (casebook.py). */
(function () {
  "use strict";

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {};
    var card = api.el("div", "visitor");
    card.appendChild(api.el("p", "story-text", board.visitor));
    var table = api.el("table", "signs");
    var head = api.el("tr");
    ["Sign", "They show"].concat(board.told ? ["Your answer would show"] : []).forEach(function (t) {
      var th = api.el("th", null, t);
      th.scope = "col";
      head.appendChild(th);
    });
    table.appendChild(head);
    board.signs.forEach(function (sign) {
      var row = api.el("tr", sign.fits === false ? "wrong" : "");
      var th = api.el("th", null, sign.name);
      th.scope = "row";
      row.appendChild(th);
      row.appendChild(api.el("td", "shown-" + sign.shown.replace(/ /g, "-"), sign.shown));
      if (board.told) row.appendChild(api.el("td", null, sign.yours + (sign.fits === false ? " \u2715" : sign.fits ? " \u2713" : "")));
      table.appendChild(row);
    });
    card.appendChild(table);
    holder.appendChild(card);

    var tell = api.el("button", "tell", "Tell the visitor");
    tell.type = "button";
    tell.dataset.key = "tell";
    tell.disabled = !board.picked || board.told;
    tell.addEventListener("click", function () { api.move({ do: "tell" }); });
    holder.appendChild(tell);

    var book = api.el("ul", "casebook");
    board.ailments.forEach(function (a) {
      var li = api.el("li", "ailment" + (a.mark === 1 ? " have" : a.mark === 2 ? " not" : "") + (marks.item === a.id ? " mark" : ""));
      li.appendChild(api.el("strong", null, a.name));
      li.appendChild(api.el("p", "facts", "Causes: " + a.signs.join(", ") + "."));
      if (a.hush.length) li.appendChild(api.el("p", "facts hush", "Hushes: " + a.hush.join(", ") + "."));
      var buttons = api.el("div", "choices");
      [[1, "They have it"], [2, "Not this"]].forEach(function (choice) {
        var b = api.el("button", null, (a.mark === choice[0] ? "\u2713 " : "") + choice[1]);
        b.type = "button";
        b.dataset.key = "ail-" + a.id + "-" + choice[0];
        b.dataset.item = a.id;
        b.dataset.to = choice[0];
        b.setAttribute("aria-pressed", String(a.mark === choice[0]));
        b.setAttribute("aria-label", choice[1] + ": " + a.name);
        b.addEventListener("click", function () { api.move({ do: "mark", item: a.id, to: a.mark === choice[0] ? 0 : choice[0] }); });
        buttons.appendChild(b);
      });
      li.appendChild(buttons);
      book.appendChild(li);
    });
    holder.appendChild(book);
  }

  window.NoyvjHealer.start({
    slug: "healer-signs",
    modules: ["casebook.py", "levels.py", "rules.py"],
    words: { done: "Written up:", locked: "A blank page" },
    draw: draw,
    tutorial: [
      { title: "A knock at the hut", text: "Work out which made-up ailments explain what the visitor shows. Nothing is timed. Skip any time." },
      { selector: "#board", title: "The visitor", text: "The card says what they show. The casebook below says what each ailment causes." },
      { selector: "#board", title: "Mark and tell", text: "Mark the ailments you think they have, then press Tell the visitor. Wrong answers cost nothing." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one ailment, then the whole answer. Only when you ask." },
      { title: "Begin", text: "Start with the ferry child. Your work is saved as you go." }
    ]
  });
})();
