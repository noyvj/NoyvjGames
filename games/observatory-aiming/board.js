/* Dish Track: draws the sky map, the turn buttons and the beat list. Glue only: whether the dish can turn and what it hears is the engine's answer
 * (dish.py). */
(function () {
  "use strict";
  var ARROWS = { L: "◀", R: "▶", U: "▲", D: "▼", H: "●" };
  var WORDS = { L: "Left", R: "Right", U: "Up", D: "Down", H: "Hold" };

  function x(around) { return 22 + around * 40; }
  function y(height) { return 8 + (3 - height) * 40; }

  function map(api, board, parent) {
    var s = api.svg("svg", { viewBox: "0 0 344 186", "class": "sky-map", role: "img" }, parent);
    var here = board.names[board.dish[0]] + ", height " + (board.dish[1] + 1);
    api.svg("title", {}, s).textContent = "The sky map. The dish points " + here + ". The list of beats below says where each source is.";
    var ridge = {};
    board.ridge.forEach(function (c) { ridge[c[0] + "," + c[1]] = true; });
    var seen = {};
    for (var h = 0; h < 4; h++) {
      api.svg("text", { x: 10, y: y(h) + 25, "class": "axis" }, s).textContent = h + 1;
      for (var a = 0; a < 8; a++) {
        api.svg("rect", { x: x(a), y: y(h), width: 39, height: 39, rx: 4, "class": ridge[a + "," + h] ? "sky-cell ridge" : "sky-cell" }, s);
        if (ridge[a + "," + h]) api.svg("path", { d: "M" + (x(a) + 2) + " " + (y(h) + 36) + " L" + (x(a) + 13) + " " + (y(h) + 8) + " L" + (x(a) + 21) + " " + (y(h) + 22) + " L" + (x(a) + 28) + " " + (y(h) + 13) + " L" + (x(a) + 37) + " " + (y(h) + 36) + " Z", "class": "hill" }, s);
      }
    }
    board.names.forEach(function (name, a) { api.svg("text", { x: x(a) + 19, y: 182, "class": "axis" }, s).textContent = name; });
    board.rows.forEach(function (row) {
      row.sources.forEach(function (spot, which) {
        var key = spot[0] + "," + spot[1], n = seen[key] = (seen[key] || 0) + 1;
        var px = x(spot[0]) + 9 + ((n - 1) % 3) * 11, py = y(spot[1]) + 11 + Math.floor((n - 1) / 3) * 11;
        var star = row.star === which;
        if (which) api.svg("rect", { x: px - 5.5, y: py - 5.5, width: 11, height: 11, "class": "mark-b" + (star ? " star" : "") }, s);
        else api.svg("circle", { cx: px, cy: py, r: 5.8, "class": "mark-a" + (star ? " star" : "") }, s);
        api.svg("text", { x: px, y: py + 3.2, "class": "mark-text" + (star ? " star" : "") }, s).textContent = row.beat;
      });
    });
    var d = api.svg("g", { transform: "translate(" + (x(board.dish[0]) + 19.5) + " " + (y(board.dish[1]) + 19.5) + ")", "class": "dish" }, s);
    api.svg("circle", { cx: 0, cy: 0, r: 17, "class": "dish-ring" }, d);
    api.svg("path", { d: "M-11 4 A11 11 0 0 0 11 4 Z M0 4 V14 M0 3 L5 -9", "class": "dish-shape" }, d);
  }

  function turn(api, way) {
    var done = api.move({ do: "turn", way: way });
    if (done && !done.ok) api.announce(done.message);
  }

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {};
    var holderMap = api.el("div", "map-holder");
    map(api, board, holderMap);
    holder.appendChild(holderMap);
    var two = board.rows[0].sources.length > 1;
    var key = (two ? "Circles are source A, squares source B. " : "Each number is where the source is on that beat. ") + "A bright mark is a listening beat (★)." + (board.cable === null ? "" : " Cable twist: " + board.twist + " (limit " + board.cable + " either way).");
    holder.appendChild(api.el("p", "note", key));

    var pad = api.el("div", "turns");
    pad.setAttribute("role", "group");
    pad.setAttribute("aria-label", "Turn the dish");
    ["L", "U", "H", "D", "R"].forEach(function (way) {
      var b = api.el("button", "turn" + (marks.way === way ? " mark" : ""));
      b.type = "button";
      b.dataset.key = "turn-" + way;
      b.dataset.way = way;
      b.disabled = board.over;
      b.setAttribute("aria-label", WORDS[way] + (way === "H" ? " still" : "") + (marks.way === way ? ", suggested" : ""));
      b.appendChild(api.el("span", "arrow", ARROWS[way]));
      b.appendChild(api.el("span", "turn-word", WORDS[way]));
      b.addEventListener("click", function () { turn(api, way); });
      pad.appendChild(b);
    });
    holder.appendChild(pad);

    var list = api.el("ol", "beats");
    board.rows.forEach(function (row) {
      var li = api.el("li");
      var b = api.el("button", "beat" + (row.star !== null ? " star" : "") + (row.heard === true ? " heard" : row.heard === false ? " missed" : "") + (marks.beat === row.beat - 1 ? " mark" : ""));
      b.type = "button";
      b.dataset.key = "beat-" + row.beat;
      b.dataset.beat = row.beat;
      b.disabled = !row.way;
      var where = row.sources.map(function (s, i) { return (row.sources.length > 1 ? "AB"[i] + " " : "") + board.names[s[0]] + (s[1] + 1); });
      var result = row.heard === true ? "✓ heard" : row.heard === false ? "✗ missed" : "";
      b.setAttribute("aria-label", "Beat " + row.beat + (row.star !== null ? ", listening beat for source " + "AB"[row.star] : "") + ". Sources at " + where.join(" and ") +
        (row.way ? ". Planned: " + WORDS[row.way] + (result ? ", " + result.slice(2) : "") + ". Tap to cut the plan back to before this beat." : ". Not planned."));
      b.appendChild(api.el("strong", null, row.beat + (row.star !== null ? " ★" + (row.sources.length > 1 ? "AB"[row.star] : "") : "")));
      where.forEach(function (w) { b.appendChild(api.el("span", "where", w)); });
      b.appendChild(api.el("span", "done-way", row.way ? ARROWS[row.way] + " " + (result ? result.slice(0, 1) : "") : "·"));
      b.addEventListener("click", function () { api.move({ do: "cut", beat: row.beat - 1 }); });
      li.appendChild(b);
      list.appendChild(li);
    });
    holder.appendChild(list);
  }

  window.NoyvjObservatory.start({
    slug: "observatory-aiming",
    modules: ["dish.py", "levels.py", "rules.py"],
    words: { done: "Recorded.", locked: "Not yet recorded" },
    draw: draw,
    key: function (event, api) {
      var way = { ArrowLeft: "L", ArrowRight: "R", ArrowUp: "U", ArrowDown: "D", s: "H", S: "H" }[event.key];
      if (way) { turn(api, way); return true; }
      if (event.key !== "Backspace") return false;
      var done = api.view().board.rows.filter(function (r) { return r.way; }).length;
      if (done) api.move({ do: "cut", beat: done - 1 });
      return true;
    },
    tutorial: [
      { title: "The tower's dish", text: "Plan the dish's turns so it hears the source on each starred beat. Nothing is timed. Skip any time." },
      { selector: "#board", title: "The sky map", text: "The numbers show where the source will be on each beat. A bright number is a listening beat." },
      { selector: "#board", title: "One turn a beat", text: "Choose left, right, up, down or hold. Tap a finished beat below to plan again from there." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then the next good turn, then the whole plan. Only when you ask." },
      { title: "Begin", text: "Find the first star. Your work is saved as you go." }
    ]
  });
})();
