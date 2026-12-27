/* Air Ways: draws the duct plan and the turn / pin switch. Glue only: every judgement is the engine's answer (rules.py, ducts.py). */
(function () {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";
  var pinning = false;
  var ENDS = [[1, 16, 0], [2, 32, 16], [4, 16, 32], [8, 0, 16]];

  function node(tag, attrs, parent) {
    var n = document.createElementNS(NS, tag);
    Object.keys(attrs).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    if (parent) parent.appendChild(n);
    return n;
  }

  function art(cell) {
    var root = node("svg", { viewBox: "0 0 32 32", "aria-hidden": "true", focusable: "false", "class": "duct-art" });
    var d = ENDS.filter(function (e) { return cell.ends & e[0]; }).map(function (e) { return "M16 16 L" + e[1] + " " + e[2]; }).join(" ");
    node("path", { d: d, "class": "shell" }, root);
    node("path", { d: d, "class": "core" }, root);
    (cell.open || []).forEach(function (side) {
      var e = ENDS.filter(function (x) { return x[0] === side; })[0];
      node("circle", { cx: 16 + (e[1] - 16) * 0.75, cy: 16 + (e[2] - 16) * 0.75, r: 3, "class": "leak" }, root);
    });
    if (cell.kind === "fan") {
      node("circle", { cx: 16, cy: 16, r: 9, "class": "hub" }, root);
      node("path", { d: "M16 16 C16 8 23 9 21 13 Z M16 16 C24 16 23 23 19 21 Z M16 16 C16 24 9 23 11 19 Z M16 16 C8 16 9 9 13 11 Z", "class": "blade" }, root);
    } else if (cell.kind === "room") {
      node("rect", { x: 8, y: 8, width: 16, height: 16, rx: 2, "class": "room" }, root);
      node("circle", { cx: 16, cy: 16, r: 3.5, "class": "lamp" }, root);
    }
    if (cell.pinned) node("path", { d: "M2 2 H11 V4 L8 6 V9 L10 11 H3 L5 9 V6 L2 4 Z", "class": "pin" }, root);
    return root;
  }

  function setMode(api, pin) {
    pinning = pin;
    api.redraw();
    api.announce(pin ? "Pinning sections." : "Turning sections.");
  }

  function modeButton(api, label, pin) {
    var b = api.el("button", null, label);
    b.type = "button";
    b.id = pin ? "mode-pin" : "mode-turn";
    b.dataset.key = b.id;
    b.setAttribute("aria-pressed", String(pinning === pin));
    b.addEventListener("click", function () { setMode(api, pin); });
    return b;
  }

  function draw(holder, view, api) {
    var board = view.board;
    var suggested = (board.marks && board.marks.cells) || [];
    var row = api.el("div", "modes");
    row.setAttribute("role", "group");
    row.setAttribute("aria-label", "What a tap does");
    row.appendChild(modeButton(api, "Turn", false));
    row.appendChild(modeButton(api, "Pin (M)", true));
    holder.appendChild(row);
    var box = api.grid(holder, board.rows, board.cols, function (r, c) {
      var cell = board.cells[r][c];
      var mark = suggested.some(function (s) { return s[0] === r && s[1] === c; });
      var words = cell.kind === "rock" ? "rock" : ({ fan: "fan", room: "working room", duct: "duct" }[cell.kind]) + " pointing " + cell.sides +
        (cell.air ? ", has air" : ", no air") + (cell.open.length ? ", open end" : "") + (cell.pinned ? ", pinned" : "");
      return { cls: "air-cell " + cell.kind + (cell.air ? " lit" : "") + (mark ? " mark" : ""),
        label: "Row " + (r + 1) + ", column " + (c + 1) + ", " + words + (mark ? ", suggested" : "") };
    }, function (r, c) { api.move({ do: pinning ? "pin" : "turn", r: r, c: c }); }, "Duct plan");
    Array.prototype.forEach.call(box.children, function (b) {
      var cell = board.cells[+b.dataset.r][+b.dataset.c];
      if (cell.kind !== "rock") {
        b.appendChild(art(cell));
        if (cell.air) b.appendChild(api.el("span", "breeze", "~"));
      }
      b.addEventListener("contextmenu", function (event) {
        event.preventDefault();
        api.move({ do: "pin", r: +b.dataset.r, c: +b.dataset.c });
      });
    });
  }

  window.NoyvjMine.start({
    slug: "mine-air",
    modules: ["ducts.py", "levels.py", "rules.py"],
    words: { done: "Breathing.", locked: "Still stale" },
    draw: draw,
    key: function (event, api) { if (event.key.toLowerCase() === "m") { setMode(api, !pinning); return true; } return false; },
    tutorial: [
      { title: "Fresh air", text: "Turn the duct sections until air reaches every working room. Skip any time." },
      { selector: "#board", title: "Turning", text: "Tap a section to turn it. Sections with air in them are bright and marked ~." },
      { selector: "#board", title: "No open ends", text: "A dot marks an end that meets nothing. Each plan has one sound way. Pin what you are sure of." },
      { selector: "#undo-button", title: "Free to change", text: "Undo and Clear cost nothing." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge follows the air, then names a section. Only when you ask." },
      { title: "Begin", text: "Start with the fresh face. Your work is saved as you go." }
    ]
  });
})();
