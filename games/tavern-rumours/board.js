/* Who Started It: draws the room, who talks to whom, and how the chosen starters' rumours spread. Glue only: the spreading is the engine's (spread.py). */
(function () {
  "use strict";
  var chosen = null, lastLevel = null;
  var MARK = { kept: "\u2713 kept", broken: "\u2715 broken", open: "\u2022 open" };

  function press(board, api, spot) {
    var held = board.starts.indexOf(spot);
    if (chosen === null || board.starts[chosen] === spot) {
      if (held === -1) { api.toast("Choose a rumour first."); api.announce("Choose a rumour first."); return; }
      var lifted = api.move({ do: "lift", rumour: held });
      if (lifted && lifted.ok) { chosen = held; api.redraw(); }
      return;
    }
    var placing = chosen;
    chosen = null;
    var done = api.move({ do: "put", rumour: placing, person: spot });
    if (!done || !done.ok) { chosen = placing; api.redraw(); }
  }

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {};
    if (view.level.id !== lastLevel) { lastLevel = view.level.id; chosen = null; }
    var list = api.el("div", "rumours");
    list.setAttribute("role", "group");
    list.setAttribute("aria-label", "Rumours, juiciest first");
    board.rumours.forEach(function (text, r) {
      var who = board.starts[r] === null ? "" : board.people[board.starts[r]].name;
      var b = api.el("button", "rumour r" + r + (marks.rumour === r ? " mark" : ""));
      b.type = "button";
      b.dataset.key = "rumour-" + r;
      b.dataset.rumour = r;
      b.setAttribute("aria-pressed", String(chosen === r));
      b.appendChild(api.el("span", "badge", String(r + 1)));
      b.appendChild(api.el("span", null, text + (who ? " (" + who + ")" : "")));
      b.addEventListener("click", function () { chosen = chosen === r ? null : r; api.redraw(); });
      list.appendChild(b);
    });
    holder.appendChild(list);

    var maxY = Math.max.apply(null, board.people.map(function (p) { return p.y; })) + 1;
    var map = api.el("div", "room");
    map.style.setProperty("--tall", maxY);
    var s = api.svg("svg", { viewBox: "0 0 400 " + maxY * 100, preserveAspectRatio: "none", "class": "links", "aria-hidden": "true", focusable: "false" }, map);
    function at(i) { return [board.people[i].x * 100 + 50, board.people[i].y * 100 + 50]; }
    board.links.forEach(function (link) {
      var a = at(link[0]), b = at(link[1]);
      api.svg("line", { x1: a[0], y1: a[1], x2: b[0], y2: b[1], "class": "link" + (link[2] ? "" : " one-way") }, s);
      if (!link[2]) {
        var angle = Math.atan2(b[1] - a[1], b[0] - a[0]) * 180 / Math.PI;
        var mx = a[0] + (b[0] - a[0]) * 0.55, my = a[1] + (b[1] - a[1]) * 0.55;
        api.svg("path", { d: "M-9 -10 L11 0 L-9 10 Z", "class": "arrow", transform: "translate(" + mx + " " + my + ") rotate(" + angle + ")" }, s);
      }
    });
    board.people.forEach(function (person, i) {
      var heard = board.heard[i];
      var starter = board.starts.indexOf(i);
      var b = api.el("button", "person" + (marks.person === i ? " mark" : "") + (heard ? " r" + heard[0] : "") + (starter >= 0 ? " starter" : ""));
      b.type = "button";
      b.dataset.key = "person-" + i;
      b.dataset.person = i;
      b.style.left = (person.x + 0.5) * 25 + "%";
      b.style.top = (person.y + 0.5) * 100 / maxY + "%";
      b.appendChild(api.el("strong", null, person.name));
      if (person.kind !== "plain") b.appendChild(api.el("span", "kind", person.kind));
      b.appendChild(api.el("span", "got", starter >= 0 ? "\u2605" + (starter + 1) : heard ? "#" + (heard[0] + 1) + " h" + heard[1] : ""));
      var tells = board.links.filter(function (l) { return l[0] === i || (l[2] && l[1] === i); }).map(function (l) { return board.people[l[0] === i ? l[1] : l[0]].name; });
      b.setAttribute("aria-label", person.name + (person.kind !== "plain" ? ", " + person.kind : "") + ", tells " + (tells.length ? tells.join(", ") : "nobody") +
        (starter >= 0 ? ", starts rumour " + (starter + 1) : heard ? ", hears rumour " + (heard[0] + 1) + " in hour " + heard[1] : "") +
        (marks.person === i ? ", suggested" : ""));
      b.addEventListener("click", function () { press(board, api, i); });
      map.appendChild(b);
    });
    holder.appendChild(map);
    holder.appendChild(api.el("p", "note", "\u2605 starts it. #2 h3 means rumour 2 arrives in hour 3. Arrows show one-way talk."));

    holder.appendChild(api.el("h3", "notes-heading", "By closing time"));
    var notes = api.el("ul", "notes");
    board.clues.forEach(function (clue) {
      var li = api.el("li", clue.state);
      li.appendChild(api.el("span", "note-state", MARK[clue.state]));
      li.appendChild(api.el("span", null, " " + clue.words));
      notes.appendChild(li);
    });
    holder.appendChild(notes);
  }

  window.NoyvjTavern.start({
    slug: "tavern-rumours",
    modules: ["spread.py", "levels.py", "rules.py"],
    words: { done: "Settled:", locked: "Still a mystery" },
    draw: draw,
    key: function (event, api) {
      var r = "123".indexOf(event.key);
      if (r < 0 || r >= api.view().board.rumours.length) return false;
      chosen = r;
      api.redraw();
      return true;
    },
    tutorial: [
      { title: "Who started it?", text: "Find who set each rumour going. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Choose a starter", text: "Tap a rumour, then a person. The map shows how it would spread, hour by hour." },
      { selector: "#board", title: "The clues", text: "What people had heard by closing. When every rumour is placed, each clue is marked." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing. Try things." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one starter, then them all. Only when you ask." },
      { title: "Begin", text: "Start with Monday murmurs. Your work is saved as you go." }
    ]
  });
})();
