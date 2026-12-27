/* Blueprint Balance: draws the roof plan (stones, beams, posts) and the beam yard. Glue only: every load is the engine's figure. */
(function () {
  "use strict";
  var picked = null, lastLevel = null;

  function place(node, col, row, span) {
    node.style.gridColumn = (col + 1) + " / span " + (span || 1);
    node.style.gridRow = String(row);
    return node;
  }

  function button(api, cls, label, aria, key, fn) {
    var b = api.el("button", cls, label);
    b.type = "button";
    b.setAttribute("aria-label", aria);
    b.dataset.key = key;
    b.addEventListener("click", fn);
    return b;
  }

  function draw(holder, view, api) {
    var board = view.board;
    if (view.level.id !== lastLevel) { lastLevel = view.level.id; picked = null; }
    var marked = (board.marks && board.marks.cols) || [];
    if (picked !== null && !board.posts.some(function (p) { return p.x === picked; })) picked = null;

    var plan = api.el("div", "plan");
    plan.style.setProperty("--cols", board.width + 1);
    plan.setAttribute("role", "group");
    plan.setAttribute("aria-label", "Roof plan");
    board.stones.forEach(function (s) {
      var stone = api.el("div", "stone" + (s.held ? "" : " loose"));
      stone.appendChild(api.el("strong", null, String(s.weight)));
      stone.appendChild(api.el("span", "tiny", s.held ? "▼" : "no beam"));
      stone.setAttribute("role", "img");
      stone.setAttribute("aria-label", "Stone weighing " + s.weight + " at space " + s.x + (s.held ? ", held" : ", no beam under it"));
      plan.appendChild(place(stone, s.x, 1));
    });
    board.beams.forEach(function (beam) {
      plan.appendChild(place(button(api, "beam", beam.from + "–" + beam.to, "Beam from " + beam.from + " to " + beam.to + ", " + (beam.b - beam.a) + " long. Lift it.",
        "beam-" + beam.a, function () { picked = null; api.move({ do: "lift", a: beam.a, b: beam.b }); }), beam.a, 2, beam.b - beam.a + 1));
    });
    for (var x = 0; x <= board.width; x++) plan.appendChild(place(api.el("span", "tick", String(x)), x, 3));
    board.posts.forEach(function (post) {
      var cls = "post" + (post.over ? " over" : "") + (post.prop ? " prop" : "") + (marked.indexOf(post.x) >= 0 ? " mark" : "");
      var b = button(api, cls, "", "Post " + post.name + " at space " + post.x + ", carries " + post.load + " of " + post.limit + (post.over ? ", too much" : "") +
        (picked === post.x ? ", chosen" : ""), "post-" + post.x, function () {
          if (picked === null) { picked = post.x; api.redraw(); api.announce("Post " + post.name + " chosen. Now choose the other end."); return; }
          var from = picked;
          picked = null;
          if (from === post.x) { api.redraw(); return; }
          api.move({ do: "lay", a: from, b: post.x });
        });
      b.appendChild(api.el("strong", null, post.name));
      b.appendChild(api.el("span", "tiny", post.load + "/" + post.limit));
      if (post.over) b.appendChild(api.el("span", "tiny", "over!"));
      b.setAttribute("aria-pressed", String(picked === post.x));
      plan.appendChild(place(b, post.x, 4));
    });
    board.footings.filter(function (f) { return !f.raised; }).forEach(function (f) {
      var b = button(api, "footing" + (marked.indexOf(f.x) >= 0 ? " mark" : ""), "", "Footing " + f.name + " at space " + f.x + ". Raise a prop that bears " + f.limit,
        "post-" + f.x, function () { picked = null; api.move({ do: "prop", x: f.x }); });
      b.appendChild(api.el("strong", null, f.name));
      b.appendChild(api.el("span", "tiny", "+" + f.limit));
      plan.appendChild(place(b, f.x, 4));
    });
    var scroller = api.el("div", "plan-scroll");
    scroller.appendChild(plan);
    holder.appendChild(scroller);

    var raised = board.footings.filter(function (f) { return f.raised; });
    if (board.footings.length) {
      var row = api.el("div", "tray");
      raised.forEach(function (f) {
        row.appendChild(button(api, "", "Take down prop " + f.name, "Take down the prop at " + f.name, "down-" + f.x, function () { picked = null; api.move({ do: "prop", x: f.x }); }));
      });
      row.appendChild(api.el("p", "note", "Props to spare: " + board.props_left + ". Footings (dashed) show what a prop there can bear."));
      holder.appendChild(row);
    }
    var yard = api.el("p", "note strong", "Beam yard: " + board.stock.map(function (s) { return "length " + s.length + " (" + s.left + " left)"; }).join(", ") + ".");
    holder.appendChild(yard);
    if (board.heavy) holder.appendChild(api.el("p", "note", "These beams are heavy: each puts half its length on both ends."));
  }

  window.NoyvjWorkshop.start({
    slug: "workshop-balance",
    modules: ["statics.py", "levels.py", "rules.py"],
    draw: draw,
    tutorial: [
      { title: "The roof on the board", text: "Stones sit over the spaces. Posts below can each bear only so much. Lay beams so everything is held. Nothing is timed and nothing ever falls. Skip any time." },
      { selector: "#board", title: "Laying a beam", text: "Tap one post, then another. A beam from the yard rests between them. Tap a beam to lift it." },
      { selector: "#board", title: "Sharing the weight", text: "A stone is shared by the two ends of its beam: the nearer post takes more. Each post shows what it carries and what it can bear." },
      { selector: "#best-line", title: "Sturdier", text: "Any plan that stands counts. The sturdiest is the one whose busiest post works least." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one beam, then a whole sturdy plan. Only when you ask." },
      { title: "Begin", text: "Start with the door lintel. Your work is saved as you go." }
    ]
  });
})();
