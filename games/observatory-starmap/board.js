/* Almanac Figures: draws the sky, the line and the figure's rules. Glue only: whether a star may be joined is the engine's answer (figure.py). */
(function () {
  "use strict";

  function starShape(api, parent, star) {
    var s = api.svg("svg", { viewBox: "0 0 40 40", "class": "star-face kind" + star.kind, "aria-hidden": "true", focusable: "false" }, parent);
    if (star.start) api.svg("circle", { cx: 20, cy: 20, r: 18, "class": "lamp-ring" }, s);
    if (star.ringed) api.svg("circle", { cx: 20, cy: 20, r: 16, "class": "visit-ring" }, s);
    if (star.end) { api.svg("circle", { cx: 20, cy: 20, r: 18, "class": "end-ring" }, s); api.svg("circle", { cx: 20, cy: 20, r: 14, "class": "end-ring" }, s); }
    var d = star.kind === 0 ? "M20 12 a8 8 0 1 1 -0.1 0 Z" : star.kind === 1 ? "M20 9 L30 20 L20 31 L10 20 Z" : "M20 8 L23 17 L33 27 L20 22 L7 27 L17 17 Z";
    api.svg("path", { d: d, "class": "star-body" }, s);
    if (star.order) api.svg("text", { x: 34, y: 12, "class": "order" }, s).textContent = star.order;
    return s;
  }

  function describe(star) {
    return star.words + ", row " + (star.r + 1) + ", column " + (star.c + 1) + (star.start ? ", the lamp star" : "") + (star.ringed ? ", must be visited" : "") +
      (star.end ? ", ending star" : "") + (star.order ? ", number " + star.order + " on the line" : "");
  }

  function move(api, id) {
    var done = api.move({ do: "join", star: id });
    if (done && !done.ok) api.announce(done.message);
  }

  function draw(holder, view, api) {
    var board = view.board, marks = board.marks || {};
    var at = {};
    board.stars.forEach(function (s) { at[s.r + "," + s.c] = s; });
    var sky = api.el("div", "sky");
    sky.style.setProperty("--cols", board.w);
    sky.style.setProperty("--rows", board.h);
    sky.setAttribute("role", "group");
    sky.setAttribute("aria-label", "The sky, " + board.h + " rows of " + board.w);
    var lines = api.svg("svg", { viewBox: "0 0 " + board.w + " " + board.h, "class": "lines", "aria-hidden": "true", focusable: "false", preserveAspectRatio: "none" }, sky);
    function seg(a, b, cls) {
      var s = board.stars[a], t = board.stars[b];
      api.svg("line", { x1: s.c + 0.5, y1: s.r + 0.5, x2: t.c + 0.5, y2: t.r + 0.5, "class": cls }, lines);
    }
    for (var i = 1; i < board.line.length; i++) seg(board.line[i - 1], board.line[i], "figure-line");
    if (board.loop) seg(board.line[board.line.length - 1], board.line[0], "figure-line closing");
    for (var r = 0; r < board.h; r++) {
      for (var c = 0; c < board.w; c++) {
        var star = at[r + "," + c];
        if (!star) { var gap = api.el("span", "gap"); gap.style.gridArea = (r + 1) + " / " + (c + 1); sky.appendChild(gap); continue; }
        var b = api.el("button", "star" + (star.order ? " joined" : "") + (marks.star === star.id ? " mark" : ""));
        b.type = "button";
        b.style.gridArea = (r + 1) + " / " + (c + 1);
        b.dataset.key = "star-" + star.id;
        b.dataset.star = star.id;
        b.setAttribute("aria-label", describe(star) + (marks.star === star.id ? ", suggested" : ""));
        starShape(api, b, star);
        (function (id) { b.addEventListener("click", function () { move(api, id); }); })(star.id);
        sky.appendChild(b);
      }
    }
    sky.addEventListener("keydown", function (event) {
      var d = { ArrowUp: [-1, 0], ArrowDown: [1, 0], ArrowLeft: [0, -1], ArrowRight: [0, 1] }[event.key];
      if (!d || event.target.dataset.star === undefined) return;
      event.preventDefault();
      var from = board.stars[+event.target.dataset.star], best = null, score = 1e9;
      board.stars.forEach(function (s) {
        var along = (s.r - from.r) * d[0] + (s.c - from.c) * d[1];
        if (along <= 0) return;
        var off = Math.abs((s.r - from.r) * d[1]) + Math.abs((s.c - from.c) * d[0]);
        if (along + off * 2 < score) { score = along + off * 2; best = s; }
      });
      if (best) sky.querySelector('[data-star="' + best.id + '"]').focus();
    });
    holder.appendChild(sky);

    holder.appendChild(api.el("h3", null, "The almanac's rules"));
    var list = api.el("ul", "rules");
    var MARK = { holds: "✓ kept", broken: "✗ not kept", open: "… to do" };
    board.rules.forEach(function (rule) {
      var li = api.el("li", "rule " + rule.state);
      li.appendChild(api.el("span", null, rule.text));
      li.appendChild(api.el("span", "rule-state", MARK[rule.state]));
      list.appendChild(li);
    });
    holder.appendChild(list);
  }

  window.NoyvjObservatory.start({
    slug: "observatory-starmap",
    modules: ["figure.py", "levels.py", "rules.py"],
    words: { done: "Redrawn.", locked: "Not yet redrawn" },
    draw: draw,
    key: function (event, api) {
      if (event.key !== "Backspace") return false;
      var line = api.view().board.line;
      if (line.length > 1) move(api, line[line.length - 1]);
      return true;
    },
    tutorial: [
      { title: "The faded almanac", text: "Draw each named figure again from its rules. Nothing is timed. Skip any time." },
      { selector: "#board", title: "One line", text: "The line starts at the star with the lamp ring. Tap a star to join it next, and tap the last star to take it back." },
      { selector: "#board", title: "The rules", text: "Under the sky are this figure's rules: how many stars, how far a line reaches, and the order of shapes." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one marked star, then the whole line. Only when you ask." },
      { title: "Begin", text: "Find the lamp star. Your work is saved as you go." }
    ]
  });
})();
