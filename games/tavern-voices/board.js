/* Overheard at the Stove: draws the regulars, the remarks and their habits. Glue only: whether a habit is kept is the engine's answer (talk.py). */
(function () {
  "use strict";
  var chosen = null, lastLevel = null;
  var MARK = { kept: "\u2713 kept", broken: "\u2715 broken", open: "\u2022 open" };

  function press(board, api, spot) {
    var there = board.who[spot];
    if (chosen === null || there === chosen) {
      if (there === null) { api.toast("Choose a regular first."); api.announce("Choose a regular first."); return; }
      var lifted = api.move({ do: "lift", remark: spot });
      if (lifted && lifted.ok) { chosen = there; api.redraw(); }
      return;
    }
    var placing = chosen;
    chosen = null;
    var done = api.move({ do: "put", speaker: placing, remark: spot });
    if (!done || !done.ok) { chosen = placing; api.redraw(); }
  }

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {};
    if (view.level.id !== lastLevel) { lastLevel = view.level.id; chosen = null; }
    var people = api.el("div", "regulars");
    people.setAttribute("role", "group");
    people.setAttribute("aria-label", "The regulars");
    board.speakers.forEach(function (name, i) {
      var used = board.who.indexOf(i);
      var b = api.el("button", "regular" + (marks.speaker === i ? " mark" : "") + (used >= 0 ? " placed" : ""), name + (used >= 0 ? " (" + (used + 1) + ")" : ""));
      b.type = "button";
      b.dataset.key = "regular-" + i;
      b.dataset.speaker = i;
      b.setAttribute("aria-pressed", String(chosen === i));
      b.addEventListener("click", function () { chosen = chosen === i ? null : i; api.redraw(); });
      people.appendChild(b);
    });
    holder.appendChild(people);

    var heard = api.el("ol", "heard");
    board.remarks.forEach(function (text, spot) {
      var li = api.el("li");
      var who = board.who[spot] === null ? null : board.speakers[board.who[spot]];
      var b = api.el("button", "remark" + (marks.remark === spot ? " mark" : ""));
      b.type = "button";
      b.dataset.key = "remark-" + spot;
      b.dataset.remark = spot;
      b.setAttribute("aria-label", "Remark " + (spot + 1) + ": " + text + " " + (who ? "Said by " + who : "No name yet") + (marks.remark === spot ? ", suggested" : ""));
      b.appendChild(api.el("span", "place", String(spot + 1)));
      var body = api.el("span", "body");
      body.appendChild(api.el("span", "said-text", "\u201c" + text + "\u201d"));
      body.appendChild(api.el("strong", "who", who || "\u2014 who?"));
      b.appendChild(body);
      b.addEventListener("click", function () { press(board, api, spot); });
      li.appendChild(b);
      heard.appendChild(li);
    });
    heard.addEventListener("keydown", function (event) {
      var step = { ArrowUp: -1, ArrowDown: 1 }[event.key], from = event.target.closest("[data-remark]");
      if (!step || !from) return;
      event.preventDefault();
      var next = heard.querySelector('[data-remark="' + (+from.dataset.remark + step) + '"]');
      if (next) next.focus();
    });
    holder.appendChild(heard);

    holder.appendChild(api.el("h3", "notes-heading", "How they talk"));
    var notes = api.el("ul", "notes");
    board.habits.forEach(function (habit) {
      var li = api.el("li", habit.state);
      li.appendChild(api.el("span", "note-state", MARK[habit.state]));
      li.appendChild(api.el("span", null, " " + habit.words));
      notes.appendChild(li);
    });
    holder.appendChild(notes);
  }

  window.NoyvjTavern.start({
    slug: "tavern-voices",
    modules: ["talk.py", "levels.py", "rules.py"],
    words: { done: "Hung up:", locked: "Still on the shelf" },
    draw: draw,
    tutorial: [
      { title: "Who said that?", text: "Give every remark back to the regular who said it. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Name a remark", text: "Tap a regular, then a remark. Each regular said exactly one." },
      { selector: "#board", title: "Listen closely", text: "Habits are read from the words themselves: questions, numbers, food, weather and so on." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one remark, then them all. Only when you ask." },
      { title: "Begin", text: "Start with a damp Tuesday. Your work is saved as you go." }
    ]
  });
})();
