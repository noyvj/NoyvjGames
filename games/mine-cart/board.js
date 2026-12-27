/* Cart Line: draws the mine floor, the track and the piece tray. Glue only: every judgement is the engine's answer (rules.py, track.py). */
(function () {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";
  var tool = "straight";
  var ENDS = [[1, 16, 0], [2, 32, 16], [4, 16, 32], [8, 0, 16]];
  var TOOLS = [["straight", "Straight (1)"], ["curve", "Curve (2)"], ["switch", "Switch (3)"], ["lift", "Take up (4)"]];

  function node(tag, attrs, parent) {
    var n = document.createElementNS(NS, tag);
    Object.keys(attrs).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    if (parent) parent.appendChild(n);
    return n;
  }
  function picture(cls) { return node("svg", { viewBox: "0 0 32 32", "aria-hidden": "true", focusable: "false", "class": cls }); }

  /* Each end is a run of bed, sleepers and rail from the middle to that side. */
  function rails(ends, loose) {
    var root = picture("rail-art");
    var open = ENDS.filter(function (e) { return ends & e[0]; });
    ["bed", "rail"].forEach(function (cls) {
      var d;
      if (open.length === 2 && ends !== 5 && ends !== 10) d = "M" + open[0][1] + " " + open[0][2] + " Q16 16 " + open[1][1] + " " + open[1][2];
      else d = open.map(function (e) { return "M16 16 L" + e[1] + " " + e[2]; }).join(" ");
      node("path", { d: d, "class": cls }, root);
    });
    (loose || []).forEach(function (side) {
      var e = ENDS.filter(function (x) { return x[0] === side; })[0];
      node("circle", { cx: 16 + (e[1] - 16) * 0.75, cy: 16 + (e[2] - 16) * 0.75, r: 3.5, "class": "loose" }, root);
    });
    return root;
  }
  function liftArt() {
    var root = picture("rail-art");
    node("path", { d: "M6 3 H26 M16 3 V7 M9 7 H23 V21 H9 Z M14 7 V21 M18 7 V21", "class": "cage" }, root);
    return root;
  }

  function setTool(api, name) {
    tool = name;
    api.redraw();
    api.announce("Tool: " + name);
  }

  function draw(holder, view, api) {
    var board = view.board;
    var suggested = (board.marks && board.marks.cells) || [];
    var row = api.el("div", "tools");
    row.setAttribute("role", "group");
    row.setAttribute("aria-label", "What a tap does");
    TOOLS.forEach(function (t) {
      var b = api.el("button", null, t[1] + (t[0] === "lift" ? "" : " ×" + board.left[t[0]]));
      b.type = "button";
      b.id = "tool-" + t[0];
      b.dataset.key = b.id;
      b.setAttribute("aria-pressed", String(tool === t[0]));
      b.addEventListener("click", function () { setTool(api, t[0]); });
      row.appendChild(b);
    });
    holder.appendChild(row);
    var box = api.grid(holder, board.rows, board.cols, function (r, c) {
      var cell = board.cells[r][c];
      var mark = suggested.some(function (s) { return s[0] === r && s[1] === c; });
      var words = cell.kind === "rock" ? "rock" : cell.kind === "lift" ? "the lift"
        : cell.kind === "face" ? "face " + cell.name + (cell.reached ? ", reaches the lift" : ", not reached")
          : cell.kind === "track" ? cell.piece + " joining " + cell.sides + (cell.loose.length ? ", loose end" : "") : "bare floor";
      return { cls: "floor " + cell.kind + (cell.reached ? " reached" : "") + (mark ? " mark" : ""),
        label: "Row " + (r + 1) + ", column " + (c + 1) + ", " + words + (mark ? ", suggested" : "") };
    }, function (r, c) {
      if (tool === "lift") api.move({ do: "lift", r: r, c: c });
      else api.move({ do: "lay", kind: tool, r: r, c: c });
    }, "Mine floor");
    Array.prototype.forEach.call(box.children, function (b) {
      var cell = board.cells[+b.dataset.r][+b.dataset.c];
      if (cell.kind === "track") b.appendChild(rails(cell.ends, cell.loose));
      if (cell.kind === "lift") { b.appendChild(liftArt()); b.appendChild(api.el("span", "tag", "Lift")); }
      if (cell.kind === "face") b.appendChild(api.el("span", "face-name", "⛏ " + cell.name + (cell.reached ? " ✓" : "")));
      b.addEventListener("contextmenu", function (event) {
        event.preventDefault();
        api.move({ do: "lift", r: +b.dataset.r, c: +b.dataset.c });
      });
    });
  }

  window.NoyvjMine.start({
    slug: "mine-cart",
    modules: ["track.py", "levels.py", "rules.py"],
    words: { done: "Rolling.", locked: "No track yet" },
    draw: draw,
    key: function (event, api) {
      var t = TOOLS[+event.key - 1];
      if (t) { setTool(api, t[0]); return true; }
      return false;
    },
    tutorial: [
      { title: "Lay the road", text: "Join every face to the lift with track. Skip any time." },
      { selector: "#board", title: "Pieces", text: "Pick a piece, then tap the floor. Tap again with the same piece to turn it." },
      { selector: "#board", title: "No loose ends", text: "A dot marks track that ends nowhere. Faces and the lift take one track each." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge points at a square, then names the piece. Only when you ask." },
      { title: "Begin", text: "Start with the short haul. Your work is saved as you go." }
    ]
  });
})();
