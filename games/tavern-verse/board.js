/* Singer's Verses: draws the song's places, the loose lines and the notes. Glue only: what fits is the engine's answer (song.py). */
(function () {
  "use strict";
  var chosen = null, lastLevel = null;
  var MARK = { kept: "\u2713 kept", broken: "\u2715 broken", open: "\u2022 open" };
  var WHY = { beats: "wrong number of beats", rhyme: "rhyme does not match its letter", flow: "sentence does not carry" };

  function dots(n) { return new Array(n + 1).join("\u25cf"); }

  function press(board, api, spot) {
    var there = board.places[spot].line;
    if (chosen === null || there === chosen) {
      if (there === null) { api.toast("Choose a line first."); api.announce("Choose a line first."); return; }
      var lifted = api.move({ do: "lift", slot: spot });
      if (lifted && lifted.ok) { chosen = there; api.redraw(); }
      return;
    }
    var placing = chosen;
    chosen = null;
    var done = api.move({ do: "put", line: placing, slot: spot });
    if (!done || !done.ok) { chosen = placing; api.redraw(); }
  }

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {}, text = {};
    if (view.level.id !== lastLevel) { lastLevel = view.level.id; chosen = null; }
    board.tray.forEach(function (t) { text[t.index] = t; });

    var places = api.el("ol", "places");
    places.setAttribute("aria-label", "The song, line by line");
    board.places.forEach(function (place, spot) {
      var line = place.line === null ? null : text[place.line];
      var li = api.el("li");
      var b = api.el("button", "place-slot" + (marks.slot === spot ? " mark" : "") + (line ? "" : " empty") + (place.problems.length ? " wrong" : ""));
      b.type = "button";
      b.dataset.key = "slot-" + spot;
      b.dataset.slot = spot;
      var why = place.problems.map(function (p) { return WHY[p]; }).join(", ");
      b.setAttribute("aria-label", "Line " + (spot + 1) + ", " + place.beats + " beats, rhyme " + place.letter + ": " +
        (line ? line.text : "empty") + (why ? ". " + why : "") + (marks.slot === spot ? ", suggested" : ""));
      b.appendChild(api.el("span", "shape", (spot + 1) + "  " + dots(place.beats) + "  " + place.letter));
      b.appendChild(api.el("span", "line-text", line ? line.text : "\u2014"));
      if (why) b.appendChild(api.el("span", "why", "\u2715 " + why));
      b.addEventListener("click", function () { press(board, api, spot); });
      li.appendChild(b);
      places.appendChild(li);
    });
    places.addEventListener("keydown", function (event) {
      var step = { ArrowUp: -1, ArrowDown: 1 }[event.key], from = event.target.closest("[data-slot]");
      if (!step || !from) return;
      event.preventDefault();
      var next = places.querySelector('[data-slot="' + (+from.dataset.slot + step) + '"]');
      if (next) next.focus();
    });
    holder.appendChild(places);

    holder.appendChild(api.el("h3", "notes-heading", "Loose lines"));
    var tray = api.el("div", "loose");
    tray.setAttribute("role", "group");
    tray.setAttribute("aria-label", "Loose lines");
    board.tray.forEach(function (t) {
      if (t.placed) return;
      var b = api.el("button", "loose-line" + (marks.line === t.index ? " mark" : ""));
      b.type = "button";
      b.dataset.key = "line-" + t.index;
      b.dataset.line = t.index;
      b.setAttribute("aria-pressed", String(chosen === t.index));
      b.appendChild(api.el("span", "line-text", t.text));
      b.appendChild(api.el("span", "shape", dots(t.beats) + "  " + t.beats + " beats \u00b7 " + t.rhyme));
      b.addEventListener("click", function () { chosen = chosen === t.index ? null : t.index; api.redraw(); });
      tray.appendChild(b);
    });
    if (!tray.firstChild) tray.appendChild(api.el("p", "note", "Every line is in a place."));
    holder.appendChild(tray);

    if (board.notes.length) {
      holder.appendChild(api.el("h3", "notes-heading", "The singer's notes"));
      var notes = api.el("ul", "notes");
      board.notes.forEach(function (note) {
        var li = api.el("li", note.state);
        li.appendChild(api.el("span", "note-state", MARK[note.state]));
        li.appendChild(api.el("span", null, " " + note.words));
        notes.appendChild(li);
      });
      holder.appendChild(notes);
    }
  }

  window.NoyvjTavern.start({
    slug: "tavern-verse",
    modules: ["song.py", "levels.py", "rules.py"],
    words: { done: "Sung again:", locked: "Still scattered" },
    draw: draw,
    tutorial: [
      { title: "Scattered pages", text: "Put each song's lines back in order. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Place a line", text: "Tap a loose line, then a place. Tap a filled place to take its line out." },
      { selector: "#board", title: "The shape", text: "Dots are beats. The same letter means a rhyme. A full stop means the next line starts with a capital." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one line, then the whole song. Only when you ask." },
      { title: "Begin", text: "Start with the lamp song. Your work is saved as you go." }
    ]
  });
})();
