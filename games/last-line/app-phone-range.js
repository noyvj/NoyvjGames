/* Last Line, phone layout: hold a finger on a plinth to see how far a tower there reaches, without building anything. The sheet's Show range
   button does the same. The ring goes with the next tap or change. */
(function () {
  "use strict";

  var A = window.LastLineApp;
  if (A.isPc) return;
  var $ = A.$;
  var view = $("board-view"), button = $("sheet-range-button");
  var HOLD = 450, timer = null, start = null, shown = null, pressed = false;

  A.hideRange = function () {
    shown = null;
    button.setAttribute("aria-pressed", "false");
    A.marks("range");
  };

  // The standing tower, or else the one built most recently (a Thorn Bow before anything has been built).
  A.showRange = function (cell) {
    var pad = A.padAt(cell);
    if (!pad || A.replay || A.view.run.over) return;
    var kind = pad.tower ? pad.tower.id : (A.recent()[0] || "thorn");
    var look = A.peek(cell, kind);
    if (!look) return;
    shown = cell;
    button.setAttribute("aria-pressed", String(A.selected === cell));
    A.drawRing(A.marks("range"), pad, look.reach, look.cells);
    A.showToast("Plinth " + pad.letter + ": a " + look.name + " reaches " + A.plural(look.cells.length, "step") + " of the coming way. Nothing built.");
    A.announce($("toast").textContent);
  };

  function cancel() {
    clearTimeout(timer);
    timer = null;
  }
  view.addEventListener("touchstart", function (e) {
    cancel();
    pressed = false;
    if (!A.isPhone() || e.touches.length !== 1 || A.replay || e.target.closest("#minimap")) return;
    if (shown !== null) A.hideRange();
    var t = e.touches[0];
    var direct = e.target.closest("button[data-cell]");
    var cell = direct ? Number(direct.getAttribute("data-cell")) : A.nearestPad(t.clientX, t.clientY);
    if (cell === null) return;
    start = { x: t.clientX, y: t.clientY };
    timer = setTimeout(function () {
      timer = null;
      pressed = true;
      A.showRange(cell);
    }, HOLD);
  }, { passive: true });
  view.addEventListener("touchmove", function (e) {
    var t = e.touches[0];
    if (timer && (e.touches.length > 1 || Math.abs(t.clientX - start.x) + Math.abs(t.clientY - start.y) > 12)) cancel();
  }, { passive: true });
  ["touchend", "touchcancel"].forEach(function (name) {
    view.addEventListener(name, function (e) {
      cancel();
      if (pressed && name === "touchend") {
        e.preventDefault();                   // no click after a long press: the sheet stays shut and nothing is chosen
        A.swallowClick();
      }
      pressed = false;
    }, { passive: false });
  });
  view.addEventListener("contextmenu", function (e) { if (A.isPhone()) e.preventDefault(); });
  button.addEventListener("click", function () {
    if (shown === A.selected) A.hideRange();
    else if (A.selected !== null) A.showRange(A.selected);
  });
  A.renderers.push(function () {
    if (shown !== null) A.hideRange();
  });
})();
