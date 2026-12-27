/* Shelf Labels: draws the jars, the herbal list and the notes. Glue only: whether a note is kept is the engine's answer (deduce.py). */
(function () {
  "use strict";
  var chosen = null, lastLevel = null;
  var SWATCH = { amber: "#c98a2b", grey: "#8a9094", russet: "#9a4a2f", cream: "#e8dcb4", green: "#4f7d4a", blue: "#4a6c99", black: "#2b2b2f" };
  var MARK = { kept: "\u2713 kept", broken: "\u2715 broken", open: "\u2022 open" };

  function jarPicture(jar, parent, api) {
    var s = api.svg("svg", { viewBox: "0 0 40 46", "class": "jar-art", "aria-hidden": "true", focusable: "false" }, parent);
    api.svg("rect", { x: 11, y: 2, width: 18, height: 7, rx: 2, fill: "#8a6236" }, s);
    api.svg("rect", { x: 5, y: 9, width: 30, height: 35, rx: 8, fill: SWATCH[jar.colour] || "#777", stroke: "#e8f2ec", "stroke-width": 1.5 }, s);
    api.svg("rect", { x: 10, y: 20, width: 20, height: 12, rx: 2, fill: "#efe3c4" }, s);
    return s;
  }

  function press(board, api, spot) {
    var there = board.jars[spot].label;
    if (chosen === null || there === chosen) {
      if (there === null) { api.toast("Choose a herb from the list first."); api.announce("Choose a herb first."); return; }
      var lifted = api.move({ do: "lift", jar: spot });
      if (lifted && lifted.ok) { chosen = there; api.redraw(); }
      return;
    }
    var placing = chosen;
    chosen = null;
    var done = api.move({ do: "put", name: placing, jar: spot });
    if (!done || !done.ok) { chosen = placing; api.redraw(); }
  }

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {};
    if (view.level.id !== lastLevel) { lastLevel = view.level.id; chosen = null; }
    var shelf = api.el("div", "shelf-row");
    shelf.setAttribute("role", "group");
    shelf.setAttribute("aria-label", "The shelf, left to right");
    board.jars.forEach(function (jar, spot) {
      var herb = jar.label === null ? null : board.herbs[jar.label];
      var b = api.el("button", "jar" + (marks.jar === spot ? " mark" : ""));
      b.type = "button";
      b.dataset.key = "jar-" + spot;
      b.dataset.jar = spot;
      b.setAttribute("aria-label", "Jar " + (spot + 1) + ", " + jar.colour + ", smells of " + jar.smell + ", " +
        (herb ? "labelled " + herb.name : "no label") + (marks.jar === spot ? ", suggested" : ""));
      b.appendChild(api.el("span", "jar-number", String(spot + 1)));
      jarPicture(jar, b, api);
      b.appendChild(api.el("span", "jar-facts", jar.colour));
      b.appendChild(api.el("span", "jar-facts", "smells of " + jar.smell));
      b.appendChild(api.el("strong", "jar-label", herb ? herb.name : "\u2014"));
      b.addEventListener("click", function () { press(board, api, spot); });
      shelf.appendChild(b);
    });
    shelf.addEventListener("keydown", function (event) {
      var step = { ArrowLeft: -1, ArrowRight: 1 }[event.key], from = event.target.closest("[data-jar]");
      if (!step || !from) return;
      event.preventDefault();
      var next = shelf.querySelector('[data-jar="' + (+from.dataset.jar + step) + '"]');
      if (next) next.focus();
    });
    holder.appendChild(shelf);

    var list = api.el("div", "herbal");
    list.setAttribute("role", "group");
    list.setAttribute("aria-label", "The herbal list");
    board.herbs.forEach(function (herb, i) {
      var b = api.el("button", "herb" + (marks.name === i ? " mark" : "") + (herb.jar !== null ? " placed" : ""));
      b.type = "button";
      b.dataset.key = "herb-" + i;
      b.dataset.herb = i;
      b.setAttribute("aria-pressed", String(chosen === i));
      b.appendChild(api.el("strong", null, herb.name));
      b.appendChild(api.el("span", null, " used for " + herb.use + (herb.jar !== null ? " (jar " + (herb.jar + 1) + ")" : "")));
      b.addEventListener("click", function () { chosen = chosen === i ? null : i; api.redraw(); });
      list.appendChild(b);
    });
    holder.appendChild(list);

    holder.appendChild(api.el("h3", "notes-heading", "Wenna's notes"));
    var notes = api.el("ul", "notes");
    board.notes.forEach(function (note) {
      var li = api.el("li", note.state);
      li.appendChild(api.el("span", "note-state", MARK[note.state]));
      li.appendChild(api.el("span", null, " " + note.words));
      notes.appendChild(li);
    });
    holder.appendChild(notes);
  }

  window.NoyvjApothecary.start({
    slug: "apothecary-labels",
    modules: ["deduce.py", "levels.py", "rules.py"],
    words: { done: "Labelled:", locked: "Still unlabelled" },
    draw: draw,
    tutorial: [
      { title: "Lost labels", text: "Work out which herb is in which jar. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Pick and label", text: "Tap a herb in the list, then a jar. Tap a labelled jar to take the label off." },
      { selector: "#board", title: "The notes", text: "Each note is marked kept, broken or still open. One labelling keeps them all." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one jar, then the whole shelf. Only when you ask." },
      { title: "Begin", text: "Start with the sill by the stove. Your work is saved as you go." }
    ]
  });
})();
