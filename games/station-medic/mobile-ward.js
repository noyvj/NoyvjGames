/* Station Medic, phone layout only (up to 600px, never the Desktop boot): the ward's touch gestures. Every gesture has a tap
   and keyboard way too. It draws nothing from the engine and holds no rule: it presses the page's own buttons. No timers
   (a tested pledge): a gesture is judged when the finger is lifted.
   R4-SMMO-1: one patient per screen: swipe left or right (or Prev and Next, or the arrow keys) between beds, with Scan,
   Treat and Care in a bottom drawer.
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

  function asking() { return Boolean(document.querySelector("dialog[open], #confirm-dialog-overlay:not([hidden])")); }
  function sheetIsOpen() { return $("sheet-panel").dataset.open === "true"; }
  function openSheet() { if (isPhone() && !sheetIsOpen()) $("sheet-tab").click(); }
  function pulled(from, x, y) {
    var dx = x - from.x, dy = y - from.y;
    return dy >= PULL && dy > 2 * Math.abs(dx);
  }
  function blocked(target) {
    if (!target || !target.closest) return true;
    if (target.closest("#sheet-panel, input, textarea, select, dialog, .confirm-dialog, [role='dialog']:not([hidden]), [draggable='true']")) return true;
    return asking();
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

  // ---- R4-SMMO-1: one bed at a time, with a drawer for the buttons ----------------------------------------------------------
  var SWIPE = 60;   // how far across the finger travels, in pixels
  var last = { index: -1, closed: false, shift: "" };

  function view() { return typeof window.stationMedicView === "function" ? window.stationMedicView() : null; }
  function current() {
    var b = document.querySelector('#patients .patient[aria-pressed="true"]');
    return b ? Number(b.dataset.patientId) : -1;
  }
  function step(by) {
    var v = view(), i = current();
    if (!v || i < 0 || v.patients.length < 2) return;
    window.stationMedicSelect((i + by + v.patients.length) % v.patients.length);
  }
  function drawerIsOpen() { return $("bedside-actions").dataset.open === "true"; }
  function setDrawer(open, focus) {
    var drawer = $("bedside-actions"), tab = $("drawer-tab");
    open = open && !drawer.hidden;
    if (open === drawerIsOpen()) return;
    if (open && sheetIsOpen()) $("sheet-close-button").click();
    drawer.dataset.open = String(open);
    tab.setAttribute("aria-expanded", String(open));
    document.documentElement.setAttribute("data-drawer", open ? "open" : "closed");
    if (open) $("bedside").scrollIntoView({ block: "start" });     // the signs stay in view above the drawer
    if (focus) (open ? $("drawer-close") : tab).focus();
  }

  // after every draw: the pager's words, and whether there is anything for the drawer to hold
  function drawBeds() {
    var v = view(), i = current();
    if (!v || i < 0) return;
    var p = v.patients[i], count = "Bed " + (i + 1) + " of " + v.patients.length;
    if ($("bed-count").textContent !== count) $("bed-count").textContent = count;
    $("bed-prev").disabled = $("bed-next").disabled = v.patients.length < 2;
    $("drawer-who").textContent = p.first + ", " + count.toLowerCase();
    // the patient who was being treated is settled: put the drawer away so the next bed can be read
    var settled = last.shift === v.shift.id && last.index >= 0 && !last.closed && v.patients[last.index] && v.patients[last.index].closed;
    last = { index: i, closed: p.closed, shift: v.shift.id };
    if (settled || p.closed) setDrawer(false);
    $("drawer-tab").hidden = p.closed;
  }

  function dragDown(node, go) {
    var from = null;
    node.addEventListener("pointerdown", function (e) { from = { x: e.clientX, y: e.clientY }; });
    node.addEventListener("pointerup", function (e) { if (from) go(e.clientX - from.x, e.clientY - from.y); from = null; });
    node.addEventListener("pointercancel", function () { from = null; });
  }

  function wireBeds() {
    $("bed-prev").addEventListener("click", function () { step(-1); });
    $("bed-next").addEventListener("click", function () { step(1); });
    var from = null;
    var bedside = $("bedside");
    bedside.addEventListener("pointerdown", function (e) {
      from = isPhone() && !e.target.closest("#bedside-actions") ? { x: e.clientX, y: e.clientY } : null;
    });
    bedside.addEventListener("pointerup", function (e) {
      if (!from) return;
      var dx = e.clientX - from.x, dy = e.clientY - from.y;
      from = null;
      if (Math.abs(dx) >= SWIPE && Math.abs(dx) > 1.5 * Math.abs(dy)) step(dx < 0 ? 1 : -1);   // swipe left: the next bed
    });
    bedside.addEventListener("pointercancel", function () { from = null; });
    bedside.addEventListener("keydown", function (e) {
      if (!isPhone() || e.ctrlKey || e.metaKey || e.altKey || (e.key !== "ArrowLeft" && e.key !== "ArrowRight")) return;
      e.preventDefault();
      step(e.key === "ArrowLeft" ? -1 : 1);
    });

    $("drawer-tab").addEventListener("click", function () { setDrawer(true, true); });
    $("drawer-close").addEventListener("click", function () { setDrawer(false, true); });
    dragDown($("drawer-tab"), function (dx, dy) { if (dy < -30) setDrawer(true, true); });
    dragDown($("drawer-head"), function (dx, dy) { if (dy > 50 && dy > Math.abs(dx)) setDrawer(false, true); });
    document.addEventListener("station-medic-want-actions", function () { if (isPhone()) setDrawer(true); });
    document.addEventListener("keydown", function (e) {
      if (e.key !== "Escape" || !drawerIsOpen() || !isPhone() || asking()) return;
      e.stopPropagation();
      setDrawer(false, true);
    }, true);
    // the sheet and the drawer share the bottom of the screen: opening one puts the other away
    new MutationObserver(function () { if (sheetIsOpen()) setDrawer(false); }).observe($("sheet-panel"), { attributes: true, attributeFilter: ["data-open"] });
    // what just happened, repeated where a phone can see it (the page's own status line stays the one that is announced)
    new MutationObserver(function () {
      $("drawer-line").textContent = $("bed-last").textContent = $("action-line").textContent;
    }).observe($("action-line"), { childList: true, characterData: true, subtree: true });
    document.addEventListener("station-medic-rendered", drawBeds);
    if (query && query.addEventListener) query.addEventListener("change", function () { if (!isPhone()) setDrawer(false); });
  }

  wirePull();
  wireBeds();
})();
