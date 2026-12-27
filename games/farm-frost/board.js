/* Frost Cloths: draws the bed, the plants and the sheets laid over them. Glue only: every judgement is the engine's answer (rules.py, frost.py). */
(function () {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";
  var tool = null, turn = 0, shown = "";

  function node(tag, attrs, parent) {
    var n = document.createElementNS(NS, tag);
    Object.keys(attrs).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    if (parent) parent.appendChild(n);
    return n;
  }
  function plantArt(kind) {
    var root = node("svg", { viewBox: "0 0 32 32", "aria-hidden": "true", focusable: "false", "class": "art " + kind + "-art" });
    if (kind === "tender") {
      node("path", { d: "M16 28 V14 M16 20 q-9 -1 -9 -9 q9 0 9 9 M16 17 q9 -1 9 -9 q-9 0 -9 9", "class": "leaf" }, root);
      node("circle", { cx: 16, cy: 9, r: 3.5, "class": "bloom" }, root);
    } else if (kind === "hardy") {
      node("path", { d: "M16 28 L16 16 M8 12 q4 -6 8 0 q4 -6 8 0 q0 8 -8 8 q-8 0 -8 -8 Z", "class": "kale" }, root);
      node("path", { d: "M25 4 v8 M21 8 h8 M22 5 l6 6 M28 5 l-6 6", "class": "flake" }, root);
    } else if (kind === "cane") {
      node("path", { d: "M10 30 L17 2 M22 30 L15 2 M10 14 H22", "class": "stick" }, root);
    }
    return root;
  }

  function setTool(api, name) {
    if (name === "turn") turn = 1 - turn;
    else tool = name;
    api.redraw();
    api.announce(name === "turn" ? (turn ? "Sheets stand tall" : "Sheets lie wide") : "Tool: " + name);
  }

  function shape(api, h, w) {
    var mini = api.el("span", "mini");
    mini.style.gridTemplateColumns = "repeat(" + w + ", 0.65rem)";
    mini.setAttribute("aria-hidden", "true");
    for (var i = 0; i < h * w; i++) mini.appendChild(api.el("span", "cloth"));
    return mini;
  }

  function draw(holder, view, api) {
    var board = view.board;
    holder.classList.add("beside");              // wide Desktop windows put the pieces beside the board
    var kinds = board.tray.map(function (t) { return t.kind; });
    if (shown !== view.level.id) { shown = view.level.id; turn = 0; tool = kinds[0]; }
    if (tool !== "lift" && kinds.indexOf(tool) < 0) tool = kinds[0];
    var suggested = (board.marks && board.marks.cells) || [];
    var row = api.el("div", "tray sheets");
    row.setAttribute("role", "group");
    row.setAttribute("aria-label", "Sheets");
    board.tray.forEach(function (sheet, i) {
      var tall = turn && sheet.turns, h = tall ? sheet.w : sheet.h, w = tall ? sheet.h : sheet.w;
      var b = api.el("button", sheet.left ? "" : "used");
      b.type = "button";
      b.id = "tool-" + sheet.kind;
      b.dataset.key = b.id;
      b.appendChild(shape(api, h, w));
      b.appendChild(api.el("span", "sheet-name", (i + 1) + " " + sheet.name + " " + h + "×" + w + ", " + sheet.left + " left"));
      b.setAttribute("aria-pressed", String(tool === sheet.kind));
      b.addEventListener("click", function () { setTool(api, sheet.kind); });
      row.appendChild(b);
    });
    [["turn", "⟳ Turn (T)", turn === 1], ["lift", "Take off (0)", tool === "lift"]].forEach(function (t) {
      var b = api.el("button", null, t[1]);
      b.type = "button";
      b.id = "tool-" + t[0];
      b.dataset.key = b.id;
      b.setAttribute("aria-pressed", String(t[2]));
      b.addEventListener("click", function () { setTool(api, t[0]); });
      row.appendChild(b);
    });
    holder.appendChild(row);
    var box = api.grid(holder, board.rows, board.cols, function (r, c) {
      var cell = board.cells[r][c];
      var mark = suggested.some(function (s) { return s[0] === r && s[1] === c; });
      var words = { tender: "tender plant", hardy: "hardy plant, keep bare", cane: "cane", soil: "bare soil" }[cell.kind];
      words += cell.sheets.length ? ", under a sheet" : cell.kind === "tender" ? ", not covered" : "";
      return { cls: "ground " + cell.kind + (cell.sheets.length ? " covered" : "") + (mark ? " mark" : ""),
        label: "Row " + (r + 1) + ", column " + (c + 1) + ", " + words + (mark ? ", suggested" : "") };
    }, function (r, c) {
      if (tool === "lift") api.move({ do: "lift", r: r, c: c });
      else api.move({ do: "lay", kind: tool, turn: turn, r: r, c: c });
    }, "The bed");
    Array.prototype.forEach.call(box.children, function (b) {
      var cell = board.cells[+b.dataset.r][+b.dataset.c];
      if (cell.kind !== "soil") b.appendChild(plantArt(cell.kind));
      if (cell.sheets.length && cell.kind === "tender") b.appendChild(api.el("span", "tick-mark", "✓"));
      b.addEventListener("contextmenu", function (event) {
        event.preventDefault();
        api.move({ do: "lift", r: +b.dataset.r, c: +b.dataset.c });
      });
    });
    board.laid.forEach(function (s, i) {
      var cloth = api.el("span", "laid tone" + (i % 4));
      cloth.style.gridColumn = (s.c + 1) + " / span " + s.w;
      cloth.style.gridRow = (s.r + 1) + " / span " + s.h;
      cloth.setAttribute("aria-hidden", "true");
      box.appendChild(cloth);
    });
    holder.appendChild(api.el("p", "note", "Leaf with a bud: tender, cover it. Leaf with a snowflake: hardy, leave it bare. Sticks: canes."));
  }

  window.NoyvjFarm.start({
    slug: "farm-frost",
    modules: ["frost.py", "levels.py", "rules.py"],
    words: { done: "Tucked in.", locked: "Not yet covered" },
    draw: draw,
    key: function (event, api) {
      if (!api.view()) return false;
      var tray = api.view().board.tray;
      if (event.key === "0") { setTool(api, "lift"); return true; }
      if (event.key.toLowerCase() === "t") { setTool(api, "turn"); return true; }
      var i = "1234".indexOf(event.key);
      if (i >= 0 && i < tray.length) { setTool(api, tray[i].kind); return true; }
      return false;
    },
    tutorial: [
      { title: "Frost is coming", text: "Cover every tender plant with as few sheets as you can. Skip any time." },
      { selector: "#board", title: "Lay a sheet", text: "Pick a sheet, then tap a square for its top-left corner. Turn swaps wide and tall." },
      { selector: "#board", title: "Leave some bare", text: "Canes would tear a sheet and hardy plants like the frost. Sheets may overlap." },
      { selector: "#undo-button", title: "Free to change", text: "Take off a sheet, Undo or Clear. It costs nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge points at a spot, then names the sheet. Only when you ask." },
      { title: "Begin", text: "Start with the lettuce bed. Your work is saved as you go." }
    ]
  });
})();
