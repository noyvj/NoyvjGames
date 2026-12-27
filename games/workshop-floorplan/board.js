/* Floor Plan: draws the floor, the passage and windows, and the list of rooms with their needs. Glue only: what fits and which needs are met
   is the engine's answer. */
(function () {
  "use strict";
  var chosen = null, turned = {}, lastLevel = null;
  var SIDE = { n: "top", s: "bottom", w: "left", e: "right" };

  function turn(api) {
    if (chosen === null) { api.announce("Choose a room first."); return; }
    turned[chosen] = turned[chosen] ? 0 : 1;
    api.redraw();
    api.announce("Room turned.");
  }

  function size(room) { return turned[room.id] ? [room.width, room.height] : [room.height, room.width]; }

  function roomButton(room, api) {
    var b = api.el("button", "room-card" + (room.placed ? " used" : ""));
    b.type = "button";
    b.dataset.key = "room-" + room.id;
    var s = size(room);
    var mini = api.el("span", "mini");
    mini.setAttribute("aria-hidden", "true");
    mini.style.gridTemplateColumns = "repeat(" + s[1] + ", 0.65rem)";
    for (var i = 0; i < s[0] * s[1]; i++) mini.appendChild(api.el("span", "wood wood" + room.id));
    b.appendChild(mini);
    b.appendChild(api.el("strong", null, room.letter + " · " + room.name + " " + s[1] + "×" + s[0]));
    var words = [];
    room.needs.forEach(function (n) {
      var mark = n.met === true ? "✓ " : n.met === false ? "✗ " : "• ";
      b.appendChild(api.el("span", "need " + (n.met === true ? "kept" : n.met === false ? "broken" : ""), mark + n.text));
      words.push(n.text + (n.met === true ? ", met" : n.met === false ? ", not met" : ""));
    });
    b.setAttribute("aria-pressed", String(chosen === room.id));
    b.setAttribute("aria-label", room.letter + ", " + room.name + ", " + s[1] + " wide and " + s[0] + " deep" + (room.placed ? ", laid" : "") + ". Needs: " + words.join("; "));
    b.addEventListener("click", function () { chosen = chosen === room.id ? null : room.id; api.redraw(); });
    return b;
  }

  function draw(holder, view, api) {
    var board = view.board;
    if (view.level.id !== lastLevel) { lastLevel = view.level.id; chosen = null; turned = {}; }
    // a laid room knows its own turn (after a reload, undo or the shown answer), so lifting it keeps that turn
    view.board.rooms.forEach(function (room) { if (room.placed) turned[room.id] = room.turned; });
    var marked = (board.marks && board.marks.cells) || [];
    var box = api.grid(holder, board.rows, board.cols, function (r, c) {
      var cell = board.cells[r][c];
      if (!cell) return { cls: "outside", disabled: true, label: "Outside the house" };
      var room = cell.room >= 0 ? board.rooms[cell.room] : null;
      var mark = marked.some(function (s) { return s[0] === r && s[1] === c; });
      var cls = cell.passage ? "passage" : room ? "wood wood" + room.id : "";
      cell.windows.forEach(function (side) { cls += " win-" + side; });
      var words = cell.passage ? "passage" : room ? room.name + " " + room.letter : "open floor";
      if (cell.windows.length) words += ", window on the " + cell.windows.map(function (s) { return SIDE[s]; }).join(" and ");
      return { text: cell.passage ? "·" : room ? room.letter : "", cls: cls + (mark ? " mark" : ""), disabled: cell.passage,
        label: "Row " + (r + 1) + ", column " + (c + 1) + ", " + words + (mark ? ", suggested" : "") };
    }, function (r, c) {
      var cell = board.cells[r][c];
      if (!cell || cell.passage) return;
      if (cell.room >= 0) { chosen = cell.room; api.move({ do: "lift", room: cell.room }); return; }
      if (chosen === null) { api.toast("Choose a room from the list first."); api.announce("Choose a room first."); return; }
      var was = chosen;
      var reply = api.move({ do: "place", room: was, turned: turned[was] || 0, r: r, c: c });
      if (reply && reply.ok) { chosen = null; api.redraw(); }
    }, "Floor of the house");
    box.classList.add("floor");
    holder.classList.add("beside");

    var list = api.el("div", "tray rooms");
    list.setAttribute("role", "group");
    list.setAttribute("aria-label", "Rooms to lay");
    board.rooms.forEach(function (room) { list.appendChild(roomButton(room, api)); });
    var turnButton = api.el("button", null, "Turn room (R)");
    turnButton.type = "button";
    turnButton.dataset.key = "turn";
    turnButton.addEventListener("click", function () { turn(api); });
    list.appendChild(turnButton);
    holder.appendChild(list);
    holder.appendChild(api.el("p", "note", "Bright edges are windows. The dotted squares are the passage from the front door."));
  }

  window.NoyvjWorkshop.start({
    slug: "workshop-floorplan",
    modules: ["plans.py", "levels.py", "rules.py"],
    draw: draw,
    key: function (event, api) { if (event.key.toLowerCase() === "r") { turn(api); return true; } return false; },
    tutorial: [
      { title: "A house in chalk", text: "Lay every room inside the walls so each has what it needs. Nothing is timed. Skip any time." },
      { selector: "#board", title: "Choose and lay", text: "Pick a room from the list, then tap where its top-left corner goes. Tap a laid room to lift it." },
      { selector: "#board", title: "What rooms need", text: "A door is a side on the passage. Light is a side with a window. Each room lists its needs, ticked as they are met." },
      { selector: "#best-line", title: "The wish", text: "The household has one extra wish. Solving counts without it; granting it is the best result." },
      { selector: "#hint-button", title: "Suggestions", text: "A nudge, then one room, then the whole house. Only when you ask." },
      { title: "Begin", text: "Start with the first hut. Your work is saved as you go." }
    ]
  });
})();
