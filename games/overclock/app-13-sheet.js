/* Overclock, part 13: a phone's module card. Hold a module (on the ring or the shelf) for half a second, or press "Module card" for the picked slot, and its
   card opens in a sheet at the bottom. The facts are the engine's (look.py). Glue only. */
(function () {
  "use strict";

  var A = window.OverclockApp;
  var $ = A.$, el = A.el;
  if (window.NOYVJ_LAYOUT === "pc") return;
  var HOLD_MS = 480;
  var press = null, held = false, returnTo = null;

  function cardOf(node) {
    if (node.hasAttribute("data-slot")) return A.peek({ about: "slot", i: Number(node.getAttribute("data-slot")) });
    var all = A.peek({ about: "catalogue" });
    var m = all && all.modules.filter(function (row) { return row.id === node.getAttribute("data-module"); })[0];
    return m ? { title: m.name, lines: [m.text].concat(m.figures), note: m.how } : null;
  }

  A.openSheet = function (node) {
    var data = node && cardOf(node);
    if (!data) return;
    returnTo = node.getAttribute("data-key") || node.id;
    A.fillCard($("sheet-body"), data);
    $("card-sheet").hidden = false;
    $("sheet-close").focus();
  };

  A.closeSheet = function () {
    if ($("card-sheet").hidden) return;
    $("card-sheet").hidden = true;
    var back = returnTo && (document.querySelector('[data-key="' + returnTo + '"]') || $(returnTo));
    if (back) back.focus({ preventScroll: true });
  };

  function drop() {
    if (press) clearTimeout(press.timer);
    press = null;
  }

  document.addEventListener("pointerdown", function (event) {
    drop();
    held = false;
    if (!A.isPhone() || event.button !== 0) return;
    var node = event.target.closest("#ring [data-slot], #shelf [data-module]");
    if (!node) return;
    press = { x: event.clientX, y: event.clientY, timer: setTimeout(function () {
      press = null;
      held = true;
      if (A.cancelDrag) A.cancelDrag();
      A.openSheet(node);
    }, HOLD_MS) };
  });
  window.addEventListener("pointermove", function (event) {
    if (press && Math.abs(event.clientX - press.x) + Math.abs(event.clientY - press.y) >= 10) drop();
  });
  window.addEventListener("pointerup", function () {
    drop();
    // The click that follows a long press must not also pick the slot or close the sheet.
    if (held) setTimeout(function () { held = false; }, 50);
  });
  window.addEventListener("pointercancel", drop);
  document.addEventListener("click", function (event) {
    if (!held) return;
    held = false;
    event.stopPropagation();
    event.preventDefault();
  }, true);
  document.addEventListener("contextmenu", function (event) {
    if (A.isPhone() && event.target.closest && event.target.closest("#ring, #shelf, #card-sheet")) event.preventDefault();
  });

  // The same card without a long press: for the picked slot, or the one about to fire.
  $("card-button").addEventListener("click", function () {
    var i = A.ui.selected === null ? 0 : A.ui.selected;
    A.openSheet($("ring").querySelector('[data-slot="' + i + '"]'));
    returnTo = "card-button";
  });
  $("sheet-close").addEventListener("click", A.closeSheet);
  $("card-sheet").addEventListener("click", function (event) { if (event.target === $("card-sheet")) A.closeSheet(); });
  document.addEventListener("keydown", function (event) {
    if ($("card-sheet").hidden) return;
    if (event.key === "Escape") { event.preventDefault(); A.closeSheet(); }
    else if (event.key === "Tab") { event.preventDefault(); $("sheet-close").focus(); }      // the only control in the sheet
  }, true);

  A.renderers.push(function () {
    var v = A.view;
    $("card-button").hidden = v.phase === "cleared";
    var i = A.ui.selected === null ? 0 : A.ui.selected;
    A.setText($("card-button"), "Module card (slot " + (i + 1) + ")");
  });
})();
