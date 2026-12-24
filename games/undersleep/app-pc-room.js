/* Undersleep, Desktop layout only: drag the things in the room round a snapping grid (or use the arrow keys), with a line about how
   each one looks to its owner. Glue only: the engine says which cells are free. */
(function () {
  "use strict";

  if (window.NOYVJ_LAYOUT !== "pc") return;
  var A = window.UndersleepApp;
  var $ = A.$, setText = A.setText;
  var holder = $("room-holder");
  var drag = null;
  A.want.room = true;

  function thingOf(target) { return target && target.closest ? target.closest(".us-thing") : null; }
  function note(thing) { if (thing) setText($("room-note"), thing.getAttribute("data-note")); }
  holder.addEventListener("pointerover", function (e) { note(thingOf(e.target)); });
  holder.addEventListener("focusin", function (e) { note(thingOf(e.target)); });

  function move(item, col, row) {
    var result = A.send({ action: "move_item", id: item, col: col, row: row });
    if (result && !result.ok) A.showToast(result.message);
    var again = holder.querySelector('.us-thing[data-item="' + item + '"]');
    if (again) { again.focus({ preventScroll: true }); note(again); }
  }

  function cellAt(event) {
    var svg = holder.querySelector("svg");
    var box = svg.getBoundingClientRect();
    var x = (event.clientX - box.left) * 320 / box.width - drag.dx, y = (event.clientY - box.top) * 170 / box.height - drag.dy;
    return { col: Math.max(0, Math.min(7, Math.round((x - 4) / 40))), row: Math.max(0, Math.min(4, Math.round((y - 8) / 31))) };
  }
  holder.addEventListener("pointerdown", function (event) {
    var thing = thingOf(event.target);
    if (!thing || event.button > 0) return;
    event.preventDefault();
    var box = holder.querySelector("svg").getBoundingClientRect();
    var x = Number(thing.getAttribute("data-x")), y = Number(thing.getAttribute("data-y"));
    drag = { thing: thing, x: x, y: y, dx: (event.clientX - box.left) * 320 / box.width - x, dy: (event.clientY - box.top) * 170 / box.height - y,
      col: Number(thing.getAttribute("data-col")), row: Number(thing.getAttribute("data-row")), moved: false };
    holder.setPointerCapture(event.pointerId);
    thing.focus({ preventScroll: true });
    note(thing);
  });
  holder.addEventListener("pointermove", function (event) {
    if (!drag) return;
    var cell = cellAt(event);
    if (cell.col === drag.col && cell.row === drag.row && !drag.moved) return;
    drag.moved = true;
    drag.to = cell;
    drag.thing.setAttribute("transform", "translate(" + (4 + cell.col * 40 - drag.x) + " " + (8 + cell.row * 31 - drag.y) + ")");
  });
  function drop(event) {
    if (!drag) return;
    var done = drag;
    drag = null;
    if (event.type === "pointercancel") done.thing.removeAttribute("transform");
    else if (done.moved && (done.to.col !== done.col || done.to.row !== done.row)) {
      done.thing.removeAttribute("transform");
      move(done.thing.getAttribute("data-item"), done.to.col, done.to.row);
    } else done.thing.removeAttribute("transform");
  }
  holder.addEventListener("pointerup", drop);
  holder.addEventListener("pointercancel", drop);

  holder.addEventListener("keydown", function (event) {
    var thing = thingOf(event.target);
    var steps = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[event.key];
    if (!thing || !steps || event.ctrlKey || event.metaKey || event.altKey) return;
    event.preventDefault();
    event.stopPropagation();
    move(thing.getAttribute("data-item"), Number(thing.getAttribute("data-col")) + steps[0], Number(thing.getAttribute("data-row")) + steps[1]);
  });
})();
