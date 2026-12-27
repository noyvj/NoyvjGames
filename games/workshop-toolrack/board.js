/* Tool Tidy: draws the rack, the heap of tools and the rules list. Glue only: what fits and which rules are kept is the engine's answer. */
(function () {
  "use strict";
  var chosen = null, turns = {}, lastLevel = null;

  function turn(api) {
    if (chosen === null) { api.announce("Choose a tool first."); return; }
    turns[chosen] = ((turns[chosen] || 0) + 1) % 4;
    api.redraw();
    api.announce("Tool turned.");
  }

  function heapButton(tool, api) {
    var b = api.el("button", tool.placed ? "used" : "");
    b.type = "button";
    b.dataset.key = "tool-" + tool.id;
    var shape = tool.shapes[turns[tool.id] || 0];
    var minC = Math.min.apply(null, shape.map(function (s) { return s[1]; }));
    var maxC = Math.max.apply(null, shape.map(function (s) { return s[1]; }));
    var maxR = Math.max.apply(null, shape.map(function (s) { return s[0]; }));
    var mini = api.el("span", "mini");
    mini.setAttribute("aria-hidden", "true");
    mini.style.gridTemplateColumns = "repeat(" + (maxC - minC + 1) + ", 0.65rem)";
    for (var r = 0; r <= maxR; r++) {
      for (var c = minC; c <= maxC; c++) {
        var dot = api.el("span", shape.some(function (s) { return s[0] === r && s[1] === c; }) ? "wood wood" + tool.tone : "");
        if (r === 0 && c === 0) dot.style.outline = "2px dotted var(--ws-text)";
        mini.appendChild(dot);
      }
    }
    var tags = tool.use + (tool.heavy ? " · heavy" : "") + (tool.daily ? " · daily" : "");
    b.appendChild(mini);
    b.appendChild(api.el("span", null, tool.letter + " · " + tool.name + (tool.placed ? " (hung)" : "")));
    b.appendChild(api.el("span", "tiny", tags));
    b.setAttribute("aria-pressed", String(chosen === tool.id));
    b.setAttribute("aria-label", tool.letter + ", " + tool.name + ", " + tags + ", " + (maxR + 1) + " tall and " + (maxC - minC + 1) + " wide" + (tool.placed ? ", hung on the rack" : ""));
    b.addEventListener("click", function () { chosen = chosen === tool.id ? null : tool.id; api.redraw(); });
    return b;
  }

  function draw(holder, view, api) {
    var board = view.board;
    if (view.level.id !== lastLevel) { lastLevel = view.level.id; chosen = null; turns = {}; }
    // a hung tool knows its own turn (after a reload, undo or the shown answer), so taking it down keeps that turn
    view.board.tools.forEach(function (tool) { if (tool.placed) turns[tool.id] = tool.turn; });
    var rules = api.el("ul", "rules");
    rules.setAttribute("aria-label", "Rules of this rack");
    board.rules.forEach(function (rule) {
      var ok = rule.started && rule.kept;
      var li = api.el("li", ok ? "kept" : rule.kept ? "" : "broken");
      li.appendChild(api.el("span", "tick", ok ? "✓ " : rule.kept ? "• " : "✗ "));
      li.appendChild(api.el("span", null, rule.text + (!rule.kept ? " (not kept)" : "")));
      rules.appendChild(li);
    });
    holder.appendChild(rules);
    holder.classList.add("beside");

    var marked = (board.marks && board.marks.cells) || [];
    api.grid(holder, board.rows, board.cols, function (r, c) {
      var cell = board.cells[r][c];
      if (!cell) return { cls: "wall", text: "✕", disabled: true, label: "Row " + (r + 1) + ", column " + (c + 1) + ", old bracket" };
      var tool = cell.tool >= 0 ? board.tools[cell.tool] : null;
      var mark = marked.some(function (s) { return s[0] === r && s[1] === c; });
      return {
        text: tool ? tool.letter : "", cls: (tool ? "wood wood" + tool.tone : "") + (mark ? " mark" : ""),
        label: "Row " + (r + 1) + ", column " + (c + 1) + ", " + (tool ? tool.name : "bare peg") + (mark ? ", suggested" : "")
      };
    }, function (r, c) {
      var cell = board.cells[r][c];
      if (!cell) return;
      if (cell.tool >= 0) { chosen = cell.tool; api.move({ do: "lift", tool: cell.tool }); return; }
      if (chosen === null) { api.toast("Choose a tool from the heap first."); api.announce("Choose a tool first."); return; }
      var was = chosen;
      var reply = api.move({ do: "place", tool: was, turns: turns[was] || 0, r: r, c: c });
      if (reply && reply.ok) { chosen = null; api.redraw(); }
    }, "Tool rack");

    var heap = api.el("div", "tray");
    heap.setAttribute("role", "group");
    heap.setAttribute("aria-label", "Heap of tools");
    board.tools.forEach(function (t) { heap.appendChild(heapButton(t, api)); });
    var turnButton = api.el("button", null, "Turn tool (R)");
    turnButton.type = "button";
    turnButton.dataset.key = "turn";
    turnButton.addEventListener("click", function () { turn(api); });
    heap.appendChild(turnButton);
    holder.appendChild(heap);
  }

  window.NoyvjWorkshop.start({
    slug: "workshop-toolrack",
    modules: ["rack.py", "levels.py", "rules.py"],
    draw: draw,
    key: function (event, api) { if (event.key.toLowerCase() === "r") { turn(api); return true; } return false; },
    tutorial: [
      { title: "A heap of tools", text: "Hang every tool on the rack and keep the rules of the house. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Choose and hang", text: "Pick a tool from the heap, then tap the square where its dotted corner goes. Tap a hung tool to take it down." },
      { selector: "#board", title: "Watch the rules", text: "Each rule shows whether it is kept. A tool may hang while a rule is still broken: fix it before the rack counts." },
      { selector: "#best-line", title: "The builder's wish", text: "An extra request. Solving counts without it; granting it is the best result." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one tool, then the whole rack. Only when you ask." },
      { title: "Begin", text: "Start with the nail by the door. Your work is saved as you go." }
    ]
  });
})();
