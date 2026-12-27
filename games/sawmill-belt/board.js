/* Sorting Belt: draws the line of logs, the switch tree, the bins and the levers. Glue only: routes and springs are the engine's answer (yard.py). */
(function () {
  "use strict";
  var W = 360, ROW = 62;

  function place(depth, node) {
    var level = Math.floor(Math.log2(node + 1)), first = Math.pow(2, level) - 1, span = W / Math.pow(2, level);
    return { x: span * (node - first + 0.5), y: 22 + level * ROW };
  }

  function diagram(api, board) {
    var depth = board.depth, height = 22 + depth * ROW + 34;
    var letters = "ABCDEFG", switches = Math.pow(2, depth) - 1;
    var root = api.svg("svg", { viewBox: "0 0 " + W + " " + height, "class": "belt", role: "img", "aria-label": "The belt: " +
      board.switches.map(function (s, i) { return "switch " + letters[i] + (s ? " right" : " left") + (board.springs.indexOf(i) >= 0 ? ", sprung" : ""); }).join("; ") +
      ". Bins from left: " + board.bins.map(function (b) { return b.name; }).join(", ") + "." });
    var lines = api.svg("g", {}, root), n, side, child;
    for (n = 0; n < switches; n++) {
      var from = place(depth, n);
      for (side = 0; side < 2; side++) {
        child = 2 * n + 1 + side;
        var to = child < switches ? place(depth, child) : { x: place(depth, child).x, y: height - 34 };
        var open = board.switches[n] === side;
        var onRoute = open && board.route.indexOf(n) >= 0;
        api.svg("line", { x1: from.x, y1: from.y, x2: to.x, y2: to.y, "class": "track" + (open ? " open" : "") + (onRoute ? " route" : "") }, lines);
      }
    }
    for (n = 0; n < switches; n++) {
      var at = place(depth, n);
      api.svg("circle", { cx: at.x, cy: at.y, r: 13, "class": "switch" }, root);
      api.svg("text", { x: at.x, y: at.y + 5, "class": "switch-name" }, root).textContent = letters[n];
      if (board.springs.indexOf(n) >= 0) api.svg("text", { x: at.x + 18, y: at.y + 5, "class": "spring" }, root).textContent = "↻";
    }
    var span = W / board.bins.length;
    board.bins.forEach(function (bin, i) {
      var x = span * (i + 0.5);
      api.svg("rect", { x: x - Math.min(span / 2 - 2, 26), y: height - 34, width: Math.min(span - 4, 52), height: 30, rx: 4, "class": "bin wood-" + bin.id + (board.goes === i ? " goes" : "") }, root);
      api.svg("text", { x: x, y: height - 14, "class": "bin-name" }, root).textContent = bin.glyph + " " + bin.letter;
    });
    return root;
  }

  function line(api, board) {
    var list = api.el("ol", "queue");
    list.setAttribute("aria-label", "Logs waiting, next first");
    board.queue.forEach(function (wood, i) {
      if (i < board.sent) return;
      var item = api.el("li", "wood-" + wood.id + (i === board.sent ? " next" : ""), wood.glyph + " " + wood.name);
      list.appendChild(item);
    });
    if (board.sent >= board.queue.length) list.appendChild(api.el("li", "", "The line is empty."));
    return list;
  }

  function draw(holder, view, api) {
    var board = view.board;
    holder.appendChild(line(api, board));
    holder.appendChild(diagram(api, board));
    var row = api.el("div", "levers");
    row.setAttribute("role", "group");
    row.setAttribute("aria-label", "Levers");
    board.levers.forEach(function (lever) {
      var b = api.el("button", board.marks && board.marks.lever === lever.id ? "suggested" : "", "Lever " + (lever.id + 1) + ": " + lever.switches.join(" + "));
      b.type = "button";
      b.id = "lever-" + lever.id;
      b.dataset.key = "lever-" + lever.id;
      b.addEventListener("click", function () { api.move({ do: "pull", lever: lever.id }); });
      row.appendChild(b);
    });
    holder.appendChild(row);
    var send = api.el("button", "primary" + (board.marks && board.marks.send ? " suggested" : ""), "Send the log (S)");
    send.type = "button";
    send.id = "send-button";
    send.dataset.key = "send";
    send.disabled = board.sent >= board.queue.length;
    send.addEventListener("click", function () { api.move({ do: "send" }); });
    holder.appendChild(send);
  }

  window.NoyvjSawmill.start({
    slug: "sawmill-belt",
    modules: ["yard.py", "levels.py", "rules.py"],
    words: { done: "Delivered.", locked: "Not yet delivered" },
    draw: draw,
    key: function (event, api) {
      var key = event.key.toLowerCase();
      var button = key === "s" ? "send-button" : /^[1-7]$/.test(key) ? "lever-" + (Number(key) - 1) : null;
      var node = button && document.getElementById(button);
      if (node && !node.disabled) { node.click(); return true; }
      return false;
    },
    tutorial: [
      { title: "The sorting belt", text: "Get every log into a bin of its own wood. The belt only moves when you send a log. Skip any time." },
      { selector: "#board", title: "The path", text: "The dashed path shows where the next log would go. Levers throw the switches, sometimes more than one." },
      { selector: "#board", title: "Send", text: "When the path ends at the right bin, send the log. Fewer pulls is better." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then the next step, then the whole order. Only when you ask." },
      { title: "Begin", text: "Start with the morning cart. Your work is saved as you go." }
    ]
  });
})();
