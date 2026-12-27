/* Family Tree: draws the tree as an indented outline, the name cards and the records. Glue only: what a record means is the engine's answer (kin.py). */
(function () {
  "use strict";
  var chosen = null, lastLevel = null;
  var MARK = { holds: "✓ holds", broken: "✗ broken", open: "… open" };

  function press(board, api, slot) {
    var there = board.places[slot].name;
    if (chosen === null || there === chosen) {
      if (there === null) { api.toast("Choose a name first."); api.announce("Choose a name first."); return; }
      var lifted = api.move({ do: "lift", slot: slot });
      if (lifted && lifted.ok) { chosen = there; api.redraw(); }
      return;
    }
    var placing = chosen;
    chosen = null;
    var done = api.move({ do: "put", name: placing, slot: slot });
    if (!done || !done.ok) { chosen = placing; api.redraw(); }
  }

  function place(board, api, slot) {
    var p = board.places[slot], marks = board.marks || {};
    var name = p.name === null ? null : board.names[p.name].name;
    var b = api.el("button", "place" + (name ? " filled" : "") + (marks.slot === slot ? " mark" : ""));
    b.type = "button";
    b.dataset.key = "place-" + slot;
    b.dataset.place = slot;
    b.setAttribute("aria-label", p.role + ": " + (name || "empty") + (marks.slot === slot ? ", suggested" : ""));
    b.appendChild(api.el("strong", null, name || "?"));
    b.appendChild(api.el("span", "role", p.married !== null ? "married in" : p.born === null ? "founder" : p.role.split(" of the ")[0]));
    b.addEventListener("click", function () { press(board, api, slot); });
    return b;
  }

  /* One family member with whoever married them, and their children indented below. */
  function branch(board, api, head) {
    var li = api.el("li", "branch");
    var couple = api.el("div", "couple");
    couple.appendChild(place(board, api, head));
    board.places.forEach(function (p, i) {
      if (p.married === head) {
        couple.appendChild(api.el("span", "join", "="));
        couple.appendChild(place(board, api, i));
      }
    });
    li.appendChild(couple);
    var children = [];
    board.places.forEach(function (p, i) { if (p.born === head) children.push(i); });
    if (children.length) {
      var list = api.el("ul", "children");
      children.forEach(function (i) { list.appendChild(branch(board, api, i)); });
      li.appendChild(list);
    }
    return li;
  }

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {};
    if (view.level.id !== lastLevel) { lastLevel = view.level.id; chosen = null; }
    if (chosen !== null && !board.names[chosen]) chosen = null;
    holder.classList.add("beside");      // on a wide window the records sit beside the tree

    if (board.quest) {
      var quest = api.el("div", "quest-card");
      quest.appendChild(api.el("strong", null, "Quest opened: " + view.level.reward));
      quest.appendChild(api.el("p", null, board.quest));
      holder.appendChild(quest);
    }
    var cards = api.el("div", "name-cards");
    cards.setAttribute("role", "group");
    cards.setAttribute("aria-label", "Names");
    board.names.forEach(function (n) {
      var b = api.el("button", (n.placed ? "used" : "") + (marks.name === n.id ? " mark" : ""), n.name);
      b.type = "button";
      b.dataset.key = "name-" + n.id;
      b.dataset.name = n.id;
      b.setAttribute("aria-pressed", String(chosen === n.id));
      b.setAttribute("aria-label", n.name + (n.placed ? ", on the tree" : ""));
      b.addEventListener("click", function () { chosen = chosen === n.id ? null : n.id; api.redraw(); });
      cards.appendChild(b);
    });
    holder.appendChild(cards);

    var tree = api.el("ul", "tree");
    tree.setAttribute("aria-label", "The family tree");
    tree.appendChild(branch(board, api, 0));
    holder.appendChild(tree);

    var records = api.el("div", "record-box tray");
    records.appendChild(api.el("h3", null, "The records"));
    var list = api.el("ol", "records");
    board.records.forEach(function (record) {
      var li = api.el("li", "record " + record.state);
      li.appendChild(api.el("span", "source", record.source + ": "));
      li.appendChild(api.el("span", null, record.text));
      li.appendChild(api.el("span", "record-state", MARK[record.state]));
      list.appendChild(li);
    });
    records.appendChild(list);
    holder.appendChild(records);
  }

  window.NoyvjLibrary.start({
    slug: "library-family",
    modules: ["kin.py", "levels.py", "rules.py"],
    words: { done: "Tree complete.", locked: "Quest not yet open" },
    draw: draw,
    tutorial: [
      { title: "Scattered records", text: "Fill each family's tree from the records. A finished tree opens that family's quest. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Names and places", text: "Tap a name, then a place. Partners sit side by side; children sit below, eldest first." },
      { selector: "#board", title: "The records", text: "Every record is true. Its mark shows whether it holds, is broken or is still open." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one marked place, then the whole tree. Only when you ask." },
      { title: "Begin", text: "Start with the Ashby family. Your work is saved as you go." }
    ]
  });
})();
