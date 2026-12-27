/* Bee Rounds: draws the garden, the bees and where they have flown. Glue only: every judgement is the engine's answer (rules.py, bees.py). */
(function () {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";
  var bee = 0, shown = "";

  function node(tag, attrs, parent) {
    var n = document.createElementNS(NS, tag);
    Object.keys(attrs).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    if (parent) parent.appendChild(n);
    return n;
  }
  function picture(cls) { return node("svg", { viewBox: "0 0 32 32", "aria-hidden": "true", focusable: "false", "class": cls }); }

  function flowerArt(cell) {
    var root = picture("art flower-art" + (cell.visit ? " done bee" + cell.visit.bee : ""));
    for (var p = 0; p < 5; p++) {
      var a = p * Math.PI * 2 / 5 - Math.PI / 2;
      node("circle", { cx: 16 + 7 * Math.cos(a), cy: 16 + 7 * Math.sin(a), r: 5.5, "class": "petal" }, root);
    }
    node("circle", { cx: 16, cy: 16, r: 4.5, "class": "heart" }, root);
    return root;
  }
  function hiveArt() {
    var root = picture("art hive-art");
    node("path", { d: "M7 28 C7 12 11 5 16 5 C21 5 25 12 25 28 Z", "class": "skep" }, root);
    node("path", { d: "M9 14 H23 M7.5 20 H24.5", "class": "band" }, root);
    node("circle", { cx: 16, cy: 25, r: 3, "class": "door" }, root);
    return root;
  }
  function beeArt(n) {
    var root = picture("art bee-art bee" + n);
    node("ellipse", { cx: 13, cy: 9, rx: 5, ry: 3.5, "class": "wing" }, root);
    node("ellipse", { cx: 21, cy: 9, rx: 5, ry: 3.5, "class": "wing" }, root);
    node("ellipse", { cx: 17, cy: 16, rx: 9, ry: 7, "class": "body" }, root);
    node("path", { d: "M14 10 V22 M20 10 V22", "class": "stripe" }, root);
    return root;
  }
  function hedgeArt() {
    var root = picture("art hedge-art");
    [[9, 20, 8], [18, 13, 9], [23, 22, 8], [15, 24, 8]].forEach(function (c) { node("circle", { cx: c[0], cy: c[1], r: c[2], "class": "bush" }, root); });
    return root;
  }

  function pick(api, i) {
    bee = i;
    api.redraw();
    api.announce("Bee " + (i + 1));
  }

  function draw(holder, view, api) {
    var board = view.board;
    if (shown !== view.level.id) { shown = view.level.id; bee = 0; }
    if (bee >= board.bees.length) bee = 0;
    var suggested = (board.marks && board.marks.cells) || [];
    var tools = api.el("div", "tools");
    tools.setAttribute("role", "group");
    tools.setAttribute("aria-label", "Which bee flies");
    board.bees.forEach(function (b, i) {
      var button = api.el("button", "pick bee" + i, "Bee " + (i + 1) + (b.left === null ? "" : " · " + b.left + " flight" + (b.left === 1 ? "" : "s")));
      button.type = "button";
      button.id = "tool-bee-" + i;
      button.dataset.key = button.id;
      button.setAttribute("aria-pressed", String(bee === i));
      button.addEventListener("click", function () { pick(api, i); });
      tools.appendChild(button);
    });
    holder.appendChild(tools);
    function beesOn(r, c) {
      return board.bees.map(function (b, i) { return b.at[0] === r && b.at[1] === c ? i : -1; }).filter(function (i) { return i >= 0; });
    }
    function reachable(r, c) { return board.bees[bee].reach.some(function (p) { return p[0] === r && p[1] === c; }); }
    var box = api.grid(holder, board.rows, board.cols, function (r, c) {
      var cell = board.cells[r][c];
      var mark = suggested.some(function (s) { return s[0] === r && s[1] === c; });
      var words = cell.kind === "hedge" ? "hedge" : cell.kind === "hive" ? "hive of bee " + (cell.bee + 1) : cell.kind === "grass" ? "grass"
        : "flower" + (cell.pair ? " " + cell.order + " of pair " + cell.pair : "") + (cell.visit ? ", visited by bee " + (cell.visit.bee + 1) : "");
      beesOn(r, c).forEach(function (i) { words += ", bee " + (i + 1) + " is here"; });
      if (cell.kind === "flower" && reachable(r, c)) words += ", in reach of bee " + (bee + 1);
      return { cls: "garden " + cell.kind + (cell.visit ? " visited" : "") + (cell.kind === "flower" && reachable(r, c) ? " reach" : "") + (mark ? " mark" : ""),
        label: "Row " + (r + 1) + ", column " + (c + 1) + ", " + words + (mark ? ", suggested" : "") };
    }, function (r, c) {
      var here = beesOn(r, c);
      if (board.cells[r][c].kind !== "flower" || board.cells[r][c].visit) {
        if (here.length) pick(api, here[0]);
        else api.toast(board.cells[r][c].kind === "flower" ? "That flower has had its visit." : "A bee flies only to flowers.");
        return;
      }
      api.move({ do: "fly", bee: bee, r: r, c: c });
    }, "The garden");
    Array.prototype.forEach.call(box.children, function (b) {
      var r = +b.dataset.r, c = +b.dataset.c, cell = board.cells[r][c];
      if (cell.kind === "flower") b.appendChild(flowerArt(cell));
      if (cell.kind === "hive") { b.appendChild(hiveArt()); b.appendChild(api.el("span", "corner hive-no", String(cell.bee + 1))); }
      if (cell.kind === "hedge") b.appendChild(hedgeArt());
      if (cell.pair) b.appendChild(api.el("span", "corner pair", cell.pair + cell.order));
      if (cell.visit) b.appendChild(api.el("span", "order-no", String(cell.visit.n)));
      beesOn(r, c).forEach(function (i, k) {
        var art = beeArt(i);
        art.style.transform = "translate(" + (k * 18 - 6) + "%, -8%)";
        b.appendChild(art);
        b.appendChild(api.el("span", "bee-no n" + k, String(i + 1)));
      });
    });
    var trails = node("svg", { viewBox: "0 0 " + board.cols + " " + board.rows, preserveAspectRatio: "none", "aria-hidden": "true", focusable: "false", "class": "trails" });
    board.bees.forEach(function (b, i) {
      if (b.path.length < 2) return;
      node("polyline", { points: b.path.map(function (p) { return (p[1] + 0.5) + "," + (p[0] + 0.5); }).join(" "), "class": "trail bee" + i }, trails);
    });
    box.appendChild(trails);
    holder.appendChild(api.el("p", "note", "Reach: " + board.reach + " squares in a straight line. A ring marks the flowers the chosen bee can fly to now."));
  }

  window.NoyvjFarm.start({
    slug: "farm-bees",
    modules: ["bees.py", "levels.py", "rules.py"],
    words: { done: "Sweet.", locked: "No honey yet" },
    draw: draw,
    key: function (event, api) {
      var i = "123".indexOf(event.key);
      if (i >= 0 && api.view() && i < api.view().board.bees.length) { pick(api, i); return true; }
      return false;
    },
    tutorial: [
      { title: "Every flower", text: "Fly the bees so that every flower gets one visit. Skip any time." },
      { selector: "#board", title: "Fly", text: "Pick a bee, then tap a flower in a straight line from it. Rings show what it can reach." },
      { selector: "#board", title: "Order matters", text: "Hedges block a flight, and a bee flies on from where it lands. Plan the way round." },
      { selector: "#undo-button", title: "Free to change", text: "Undo brings a bee back. It costs nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge names a bee, then a flower, or says when to undo. Only when you ask." },
      { title: "Begin", text: "Start with the window herbs. Your work is saved as you go." }
    ]
  });
})();
