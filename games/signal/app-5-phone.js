/* Signal, part 5 (loads before app.js): phone-only gestures. R4-SIMO-3 (tap pings, hold marks, a Settings option). */
(function () {
  "use strict";

  var A = window.SignalPage;
  var $ = A.$, lsGet = A.lsGet, lsSet = A.lsSet, renderStatus = A.renderStatus,
      saveResumeState = A.saveResumeState, setMessage = A.setMessage;

  // ---- hold to mark (R4-SIMO-3) ----------------------------------------------------------------------------
  // Off by default and kept on this device. With it on, a tap still uses the tool (Ping unless you switch), and holding a
  // tile with a finger marks or unmarks it, in place of the radial menu. The tool buttons and Space stay as other ways in.
  var HOLD_KEY = "signal-hold-mark";
  var HOLD_MS = 450;
  var timer = null, held = null, swallowClick = false, lastPointer = "";

  function holdMarks() { return lsGet(HOLD_KEY) === "on"; }

  function cancelHold() { clearTimeout(timer); timer = null; held = null; }

  function fireHold() {
    var cell = held && held.cell;
    cancelHold();
    if (!cell || !A.view || A.view.status !== "inprogress") return;
    swallowClick = true;   // lifting the finger must not ping the tile that was just marked
    A.cursor = { r: Number(cell.getAttribute("data-r")), c: Number(cell.getAttribute("data-c")) };
    saveResumeState();
    if (navigator.vibrate && document.documentElement.getAttribute("data-reduced-motion") !== "true") navigator.vibrate(30);
    A.act({ action: "mark", r: A.cursor.r, c: A.cursor.c });
  }

  function wireHold(board) {
    board.addEventListener("pointerdown", function (ev) {
      lastPointer = ev.pointerType;
      swallowClick = false;
      cancelHold();
      if (ev.pointerType !== "touch" || !ev.isPrimary || !holdMarks()) return;
      var cell = ev.target.closest(".cell");
      if (!cell) return;
      held = { cell: cell, x: ev.clientX, y: ev.clientY };
      timer = setTimeout(fireHold, HOLD_MS);
    }, true);
    board.addEventListener("pointermove", function (ev) {
      if (held && (Math.abs(ev.clientX - held.x) > 12 || Math.abs(ev.clientY - held.y) > 12)) cancelHold();
    });
    ["pointerup", "pointercancel"].forEach(function (name) { board.addEventListener(name, cancelHold); });
    document.addEventListener("pointerdown", function (ev) { if (!ev.isPrimary) cancelHold(); });   // a second finger is a pinch
    board.addEventListener("click", function (ev) {
      if (!swallowClick) return;
      swallowClick = false;
      ev.stopPropagation();
      ev.preventDefault();
    }, true);
    // A long press also raises "contextmenu" on many phones, which would mark a second time.
    board.addEventListener("contextmenu", function (ev) {
      if (lastPointer !== "touch" || !holdMarks()) return;
      ev.preventDefault();
      ev.stopPropagation();
      if (held) fireHold();
    }, true);
  }

  function wireHoldSetting() {
    var box = $("hold-mark-checkbox");
    if (!box) return;
    box.checked = holdMarks();
    box.addEventListener("change", function () {
      lsSet(HOLD_KEY, box.checked ? "on" : "off");
      if (box.checked && A.view) { A.tool = "ping"; saveResumeState(); renderStatus(); }
      setMessage(box.checked ? "Tap a tile to ping it; hold it to mark it." : "Holding a tile opens the small menu again.");
    });
    $("display-reset-button").addEventListener("click", function () { lsSet(HOLD_KEY, "off"); box.checked = false; });
  }

  function init() {
    wireHold($("board"));
    wireHoldSetting();
  }

  // what the other parts use (see the File map in CLAUDE.md)
  A.holdMarks = holdMarks;

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
