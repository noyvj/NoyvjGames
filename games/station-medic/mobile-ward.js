/* Station Medic, phone layout only (up to 600px, never the Desktop boot): the ward's touch gestures. Every gesture has a tap
   and keyboard way too. It draws nothing from the engine and holds no rule: it presses the page's own buttons. No timers
   (a tested pledge): a gesture is judged when the finger is lifted.
   R4-SMMO-4: pull down to open the Condition Sheet (from the top of the page, or from the strip above the ward). */
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  function isPc() { return window.NOYVJ_LAYOUT === "pc" || document.documentElement.getAttribute("data-layout") === "pc"; }
  var query = window.matchMedia ? window.matchMedia("(max-width: 600px)") : null;
  function isPhone() { return !isPc() && Boolean(query && query.matches); }
  window.StationMedicPhone = { isPhone: isPhone };

  // ---- R4-SMMO-4: pull down for the sheet ------------------------------------------------------------------------------------
  var PULL = 80;   // how far down the finger travels, in pixels

  function sheetIsOpen() { return $("sheet-panel").dataset.open === "true"; }
  function openSheet() { if (isPhone() && !sheetIsOpen()) $("sheet-tab").click(); }
  function pulled(from, x, y) {
    var dx = x - from.x, dy = y - from.y;
    return dy >= PULL && dy > 2 * Math.abs(dx);
  }
  function blocked(target) {
    if (!target || !target.closest) return true;
    if (target.closest("#sheet-panel, input, textarea, select, dialog, .confirm-dialog, [role='dialog'], [draggable='true']")) return true;
    return Boolean(document.querySelector("dialog[open], .confirm-dialog"));
  }

  function wirePull() {
    var strip = $("sheet-pull"), from = null, dragged = false;
    strip.addEventListener("click", function (e) { if (!dragged || e.detail === 0) openSheet(); dragged = false; });   // detail 0 = keyboard
    strip.addEventListener("pointerdown", function (e) {
      from = { x: e.clientX, y: e.clientY }; dragged = false;
      if (strip.setPointerCapture) strip.setPointerCapture(e.pointerId);
    });
    strip.addEventListener("pointerup", function (e) {
      // any drag is not a tap (so the click that follows it is ignored); only a downward pull opens
      if (from && Math.abs(e.clientX - from.x) + Math.abs(e.clientY - from.y) > 12) {
        dragged = true;
        if (pulled(from, e.clientX, e.clientY)) openSheet();
      }
      from = null;
    });
    strip.addEventListener("pointercancel", function () { from = null; });

    // anywhere on the page, but only when it is already scrolled to the top (so an ordinary scroll up is never taken)
    var touch = null;
    document.addEventListener("touchstart", function (e) {
      var t = e.touches[0];
      touch = isPhone() && e.touches.length === 1 && window.scrollY <= 0 && !sheetIsOpen() && !blocked(e.target) && !e.target.closest("#sheet-pull")
        ? { x: t.clientX, y: t.clientY } : null;
    }, { passive: true });
    document.addEventListener("touchend", function (e) {
      var t = e.changedTouches[0];
      if (touch && window.scrollY <= 0 && pulled(touch, t.clientX, t.clientY)) openSheet();
      touch = null;
    }, { passive: true });
    document.addEventListener("touchcancel", function () { touch = null; }, { passive: true });
  }

  wirePull();
})();
