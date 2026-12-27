/* Reading Order: draws the pile of papers, earliest on top. Glue only: whether the order is right is the engine's answer (timeline.py). */
(function () {
  "use strict";
  var chosen = null, lastLevel = null;

  /* A small drawing for the kind of paper. */
  var ICONS = {
    "letter": "M3 6h18v12H3z M3 6l9 7 9-7", "journal page": "M6 3h12v18H6z M9 8h6 M9 12h6 M9 16h4",
    "note": "M4 4h16v11l-5 5H4z M15 20v-5h5", "postcard": "M3 5h18v14H3z M12 5v14 M15 9h3v3h-3z M6 10h3 M6 14h3"
  };

  function draw(holder, view, api) {
    var board = view.board, papers = board.papers, marks = board.marks || {};
    if (view.level.id !== lastLevel) { lastLevel = view.level.id; chosen = null; }
    if (chosen !== null && chosen >= papers.length) chosen = null;
    var list = api.el("ol", "papers");
    list.setAttribute("aria-label", "Papers, earliest first");
    papers.forEach(function (paper, at) {
      var li = api.el("li", "paper" + (marks.doc === paper.id ? " mark" : "") + (chosen === at ? " chosen" : ""));
      var pick = api.el("button", "paper-body");
      pick.type = "button";
      pick.dataset.key = "paper-" + paper.id;
      pick.dataset.at = at;
      pick.setAttribute("aria-pressed", String(chosen === at));
      var head = api.el("span", "paper-head");
      var icon = api.svg("svg", { viewBox: "0 0 24 24", "class": "paper-icon", "aria-hidden": "true", focusable: "false" }, head);
      api.svg("path", { d: ICONS[paper.kind] || ICONS.note }, icon);
      head.appendChild(api.el("strong", null, (at + 1) + ". " + paper.title));
      pick.appendChild(head);
      pick.appendChild(api.el("span", "paper-text", paper.text));
      pick.addEventListener("click", function () {
        if (chosen === null) { chosen = at; api.redraw(); api.announce("Chosen. Tap another paper to swap."); return; }
        var from = chosen;
        chosen = null;
        if (from === at) api.redraw(); else api.move({ do: "swap", a: from, b: at });
      });
      li.appendChild(pick);
      var arrows = api.el("span", "arrows");
      [["up", "▲", -1, "earlier"], ["down", "▼", 1, "later"]].forEach(function (spec) {
        var b = api.el("button", null, spec[1]);
        b.type = "button";
        b.dataset.key = spec[0] + "-" + paper.id;
        b.dataset.move = spec[0];
        b.setAttribute("aria-label", "Move " + paper.title + " " + spec[3]);
        b.disabled = at + spec[2] < 0 || at + spec[2] >= papers.length;
        b.addEventListener("click", function () { chosen = null; api.move({ do: "swap", a: at, b: at + spec[2] }); });
        arrows.appendChild(b);
      });
      li.appendChild(arrows);
      list.appendChild(li);
    });
    holder.appendChild(api.el("p", "note", "Earliest"));
    holder.appendChild(list);
    holder.appendChild(api.el("p", "note", "Latest"));
  }

  window.NoyvjLibrary.start({
    slug: "library-order",
    modules: ["timeline.py", "levels.py", "rules.py"],
    words: { done: "In order.", locked: "Still muddled" },
    draw: draw,
    tutorial: [
      { title: "Undated papers", text: "Put the letters and journal pages in the order they were written, oldest on top. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Read the details", text: "The same things turn up again: a bridge, a well, a child. They only change one way, so a later stage means a later paper." },
      { selector: "#board", title: "Swap them", text: "Tap one paper and then another, or use the arrows." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one paper's place, then the whole order. Only when you ask." },
      { title: "Begin", text: "Start with the kitchen drawer. Your work is saved as you go." }
    ]
  });
})();
