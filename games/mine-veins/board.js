/* Vein Survey: draws the rock face, its totals and the ore / rock switch. Glue only: every judgement is the engine's answer (rules.py). */
(function () {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";
  var rockMode = false;

  function shape(kind) {
    var root = document.createElementNS(NS, "svg");
    root.setAttribute("viewBox", "0 0 32 32");
    root.setAttribute("aria-hidden", "true");
    root.setAttribute("class", "mark-icon");
    var path = document.createElementNS(NS, "path");
    path.setAttribute("d", kind === "ore" ? "M16 3 L27 13 L22 29 H10 L5 13 Z M5 13 H27 M16 3 L11 13 L16 29 L21 13 Z" : "M9 9 L23 23 M23 9 L9 23");
    root.appendChild(path);
    return root;
  }

  function setMode(api, rock) {
    rockMode = rock;
    api.redraw();
    api.announce(rock ? "Marking rock." : "Marking ore.");
  }

  function modeButton(api, label, rock) {
    var b = api.el("button", null, label);
    b.type = "button";
    b.id = rock ? "mode-rock" : "mode-ore";
    b.dataset.key = b.id;
    b.setAttribute("aria-pressed", String(rockMode === rock));
    b.addEventListener("click", function () { setMode(api, rock); });
    return b;
  }

  function totalButton(api, axis, i, t) {
    var met = t.have === t.need, over = t.have > t.need;
    var b = api.el("button", "total" + (met ? " met" : "") + (over ? " over" : ""), String(t.need));
    b.type = "button";
    b.dataset.key = "total-" + axis + "-" + i;
    b.setAttribute("aria-label", (axis === "r" ? "Row " : "Column ") + (i + 1) + " total " + t.need + ", " + t.have + " marked" +
      (met && t.open ? ". Press to fill the rest with rock" : ""));
    b.addEventListener("click", function () { api.move({ do: "line", axis: axis, i: i }); });
    return b;
  }

  function draw(holder, view, api) {
    var board = view.board, n = board.size;
    var suggested = (board.marks && board.marks.cells) || [];
    var row = api.el("div", "modes");
    row.setAttribute("role", "group");
    row.setAttribute("aria-label", "What a tap marks");
    row.appendChild(modeButton(api, "Ore", false));
    row.appendChild(modeButton(api, "Rock (M)", true));
    holder.appendChild(row);
    var face = api.el("div", "face");
    face.style.setProperty("--n", n);
    var top = api.el("div", "col-totals");
    board.cols.forEach(function (t, i) { top.appendChild(totalButton(api, "c", i, t)); });
    var side = api.el("div", "row-totals");
    board.rows.forEach(function (t, i) { side.appendChild(totalButton(api, "r", i, t)); });
    face.appendChild(api.el("span", "corner"));
    face.appendChild(top);
    face.appendChild(side);
    var box = api.grid(face, n, n, function (r, c) {
      var kind = board.cells[r][c];
      var given = board.given.some(function (g) { return g[0] === r && g[1] === c; });
      var mark = suggested.some(function (s) { return s[0] === r && s[1] === c; });
      var words = { unknown: "not decided", ore: "ore", rock: "rock" }[kind];
      return { cls: "stone " + kind + (given ? " given" : "") + (mark ? " mark" : ""),
        label: "Row " + (r + 1) + ", column " + (c + 1) + ", " + words + (given ? ", surveyed" : "") + (mark ? ", suggested" : "") };
    }, function (r, c) { api.move({ do: "set", r: r, c: c, to: rockMode ? 2 : 1 }); }, "Rock face");
    Array.prototype.forEach.call(box.children, function (b) {
      if (b.classList.contains("ore")) b.appendChild(shape("ore"));
      if (b.classList.contains("rock")) b.appendChild(shape("rock"));
      b.addEventListener("contextmenu", function (event) {
        event.preventDefault();
        api.move({ do: "set", r: +b.dataset.r, c: +b.dataset.c, to: 2 });
      });
    });
    holder.appendChild(face);
  }

  window.NoyvjMine.start({
    slug: "mine-veins",
    modules: ["veins.py", "levels.py", "rules.py"],
    words: { done: "Surveyed.", locked: "Still in the rock" },
    draw: draw,
    key: function (event, api) { if (event.key.toLowerCase() === "m") { setMode(api, !rockMode); return true; } return false; },
    tutorial: [
      { title: "Under the rock", text: "Find every vein of ore from the totals. Each face has one answer. Skip any time." },
      { selector: "#board", title: "Totals", text: "A number says how many squares of ore its row or column holds. Veins are straight and never touch, even at a corner." },
      { selector: "#board", title: "Ore or rock", text: "Choose Ore or Rock, then tap. Right-click also marks rock. A met total can be tapped to fill its line with rock." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge points at a line, then names a square. Only when you ask." },
      { title: "Begin", text: "Start at the adit mouth. Your work is saved as you go." }
    ]
  });
})();
