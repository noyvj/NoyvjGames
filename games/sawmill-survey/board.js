/* Forest Survey: draws the fog grid and the walk / mark switch. Glue only: every number and judgement is the engine's answer (woods.py). */
(function () {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";
  var marking = false;

  function treeIcon() {
    var root = document.createElementNS(NS, "svg");
    root.setAttribute("viewBox", "0 0 32 32");
    root.setAttribute("aria-hidden", "true");
    root.setAttribute("class", "tree-icon");
    var path = document.createElementNS(NS, "path");
    path.setAttribute("d", "M16 2 L25 15 H21 L28 26 H19 V30 H13 V26 H4 L11 15 H7 Z");
    root.appendChild(path);
    return root;
  }

  function setMode(api, mark) {
    marking = mark;
    api.redraw();
    api.announce(marking ? "Marking trees." : "Walking.");
  }

  function modeButton(api, label, mark) {
    var b = api.el("button", null, label);
    b.type = "button";
    b.id = mark ? "mode-mark" : "mode-walk";
    b.dataset.key = b.id;
    b.setAttribute("aria-pressed", String(marking === mark));
    b.addEventListener("click", function () { setMode(api, mark); });
    return b;
  }

  function draw(holder, view, api) {
    var board = view.board;
    var marked = (board.marks && board.marks.cells) || [];
    var row = api.el("div", "modes");
    row.setAttribute("role", "group");
    row.setAttribute("aria-label", "What a tap does");
    row.appendChild(modeButton(api, "Walk", false));
    row.appendChild(modeButton(api, "Mark tree (M)", true));
    holder.appendChild(row);
    var box = api.grid(holder, board.rows, board.cols, function (r, c) {
      var cell = board.cells[r][c];
      var suggested = marked.some(function (s) { return s[0] === r && s[1] === c; });
      var words = { pond: "pond", tree: "tree marked", fog: "fog" }[cell.kind] || (cell.n + " trees around");
      var text = cell.kind === "open" ? (cell.n ? String(cell.n) : "") : cell.kind === "pond" ? "≈" : "";
      return { text: text, cls: "survey " + cell.kind + (cell.n ? " n" + cell.n : "") + (suggested ? " mark" : ""),
        label: "Row " + (r + 1) + ", column " + (c + 1) + ", " + words + (suggested ? ", suggested" : "") };
    }, function (r, c) { api.move({ do: marking ? "mark" : "walk", r: r, c: c }); }, "Forest, hidden by fog");
    Array.prototype.forEach.call(box.children, function (b) {
      if (b.classList.contains("tree")) b.appendChild(treeIcon());
      b.addEventListener("contextmenu", function (event) {
        event.preventDefault();
        api.move({ do: "mark", r: +b.dataset.r, c: +b.dataset.c });
      });
    });
  }

  window.NoyvjSawmill.start({
    slug: "sawmill-survey",
    modules: ["woods.py", "levels.py", "rules.py"],
    words: { done: "Mapped.", locked: "Still in fog" },
    draw: draw,
    key: function (event, api) { if (event.key.toLowerCase() === "m") { setMode(api, !marking); return true; } return false; },
    tutorial: [
      { title: "Into the fog", text: "Walk the clear squares and mark the trees. Every wood can be finished by reasoning, never by guessing. Skip any time." },
      { selector: "#board", title: "The numbers", text: "A number says how many trees stand around that square, corners included." },
      { selector: "#board", title: "Walk or mark", text: "Choose Walk or Mark tree, then tap. Right-click also marks." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing, and a bumped tree only counts against a clean survey." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge points at a number, then names a square. Only when you ask." },
      { title: "Begin", text: "Start with the mill copse. Your work is saved as you go." }
    ]
  });
})();
