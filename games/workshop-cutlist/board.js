/* Cut List: draws the order slip and the yard of logs. Glue only: what fits and what it costs is the engine's answer. */
(function () {
  "use strict";
  var size = null, lastLevel = null, slip = [];

  function choose(value, api) {
    var found = slip.filter(function (s) { return s.size === value && s.left > 0; })[0];
    if (!found) { api.announce("No " + value + " plank left on the slip."); return false; }
    size = value;
    api.redraw();
    api.announce("Cutting planks " + value + " long.");
    return true;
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
    slip = board.slip;
    if (view.level.id !== lastLevel) { lastLevel = view.level.id; size = null; }
    var open = slip.filter(function (s) { return s.left > 0; });
    if (!open.some(function (s) { return s.size === size; })) size = open.length ? open[0].size : null;
    var marks = board.marks || {};

    var tray = api.el("div", "tray slip");
    tray.setAttribute("role", "group");
    tray.setAttribute("aria-label", "Order slip");
    slip.forEach(function (s) {
      var b = button(api, s.left ? "" : "used", s.size + " × " + s.left, "Plank " + s.size + " long, " + s.left + " of " + s.total + " still to cut", "size-" + s.size, function () { choose(s.size, api); });
      b.appendChild(api.el("span", "tiny", s.left ? "length × left" : "all cut"));
      b.disabled = !s.left;
      b.setAttribute("aria-pressed", String(size === s.size));
      tray.appendChild(b);
    });
    holder.appendChild(tray);

    var yard = api.el("div", "yard");
    board.logs.forEach(function (log) {
      var row = api.el("div", "log-row");
      row.appendChild(api.el("p", "log-name", "Log " + log.number + " · " + log.total + " long" + (log.knot ? " · knotted" : "")));
      var bar = api.el("div", "log-bar");
      bar.style.width = Math.max(55, log.total / board.longest * 100) + "%";
      log.segments.forEach(function (seg, index) {
        if (index) { var knot = api.el("span", "knot", "●"); knot.setAttribute("role", "img"); knot.setAttribute("aria-label", "Knot"); bar.appendChild(knot); }
        var part = api.el("div", "segment");
        part.style.flexGrow = seg.length;
        seg.pieces.forEach(function (p, i) {
          var cut = button(api, "plank" + (marks.slot === seg.slot && marks.size === p && !seg.room ? " mark" : ""), String(p),
            "Plank " + p + " cut from log " + log.number + ". Return it to the slip", "cut-" + seg.slot + "-" + i, function () { api.move({ do: "return", size: p, slot: seg.slot }); });
          cut.style.flexGrow = p;
          part.appendChild(cut);
        });
        if (seg.room > 0) {
          var can = size !== null && size <= seg.room;
          var marked = marks.slot === seg.slot;
          var free = button(api, "free" + (marked ? " mark" : ""), can ? "Cut " + size : seg.room + " free",
            "Log " + log.number + (log.knot ? ", part " + (index + 1) : "") + ", room for " + seg.room + (can ? ". Cut " + size + " here" : "") + (marked ? ", suggested" : ""),
            "seg-" + seg.slot, function () { if (size !== null) api.move({ do: "cut", size: size, slot: seg.slot }); });
          free.style.flexGrow = seg.room;
          free.disabled = !can;
          part.appendChild(free);
        }
        bar.appendChild(part);
      });
      row.appendChild(bar);
      yard.appendChild(row);
    });
    holder.appendChild(yard);
    if (board.kerf) holder.appendChild(api.el("p", "note", "The saw eats " + board.kerf + " between two planks on the same part of a log."));
  }

  window.NoyvjWorkshop.start({
    slug: "workshop-cutlist",
    modules: ["packing.py", "levels.py", "rules.py"],
    draw: draw,
    key: function (event, api) { return /^[2-9]$/.test(event.key) ? choose(Number(event.key), api) : false; },
    tutorial: [
      { title: "The order slip", text: "The builder needs planks of certain lengths. Cut them from the logs in the yard. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Choose, then cut", text: "Pick a plank size on the slip, then press Cut on a log with room. Press a cut plank to take it back." },
      { selector: "#best-line", title: "Waste nothing", text: "Every log you cut into is counted in full. Cutting the slip is enough; doing it with the least timber is the best result." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one cut, then the whole cutting plan. Only when you ask." },
      { title: "Begin", text: "Start with the bench boards. Your work is saved as you go." }
    ]
  });
})();
