/* Logic Gates, Classic page on a phone or touch screen: board zoom (R4-LGMO-3) and fit (R4-LGMO-10).
   The SVG keeps its natural width and height attributes; the zoom sets its CSS size and #board-scroll (a native scroller)
   does the panning, so arrow keys and one-finger scrolling keep working. Nothing here is saved in a save code; the one
   stored choice is the per-device "fit" flag. app.js tells this file about each redraw with the "lg:view" event. */
(function () {
  "use strict";
  var FIT_KEY = "logic-gates:fit-board";
  var ZOOM_MAX = 3;
  var z = 1, pinch = null, lastTap = null;

  function $(id) { return document.getElementById(id); }
  function lsGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function lsSet(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* convenience only */ } }
  function desktop() { return window.NOYVJ_LAYOUT === "pc"; }
  function phone() {
    if (desktop()) return false;
    try { return window.innerWidth <= 600 || window.matchMedia("(pointer: coarse)").matches; } catch (e) { return window.innerWidth <= 600; }
  }
  function page() { return window.LogicGatesPage; }
  function announce(text) { if (page()) page().announce(text); }
  function view() { return page() ? page().view() : null; }

  // ---- zoom ----------------------------------------------------------------------------------------
  function fitOn() { return lsGet(FIT_KEY) === "1"; }
  function natural() {
    var s = $("lg-board");
    return s ? { w: parseFloat(s.getAttribute("width")) || 1, h: parseFloat(s.getAttribute("height")) || 1 } : null;
  }
  function fitLevel() {
    var n = natural(), sc = $("board-scroll");
    if (!n || !sc || !sc.clientWidth) return 1;
    return Math.max(0.2, Math.min(1, (sc.clientWidth - 12) / n.w));
  }
  function apply() {
    var s = $("lg-board"), n = natural(), holder = $("board-holder"), fit = fitOn() && phone();
    if (desktop() || !s) return;
    holder.classList.toggle("lg-fit", fit);
    $("lg-fit-btn").setAttribute("aria-pressed", String(fitOn()));
    if (fit) z = fitLevel();
    z = Math.max(Math.min(fitLevel(), 1), Math.min(ZOOM_MAX, z));
    s.style.width = z === 1 ? "" : Math.round(n.w * z) + "px";
    s.style.height = z === 1 ? "" : Math.round(n.h * z) + "px";
    $("zoom-level").textContent = Math.round(z * 100) + "%";
  }
  function setFit(on) {
    lsSet(FIT_KEY, on ? "1" : "0");
    if (!on) z = 1;
    apply();
    if (on) { $("board-scroll").scrollLeft = 0; $("board-scroll").scrollTop = 0; }
    announce(on ? "Board fitted to the screen." : "Board at full size, scroll to see all of it.");
  }
  function zoomAt(nz, clientX, clientY) {
    var sc = $("board-scroll");
    if (desktop() || !$("lg-board")) return;
    if (fitOn()) lsSet(FIT_KEY, "0");
    var r = sc.getBoundingClientRect();
    var ox = clientX === undefined ? sc.clientWidth / 2 : clientX - r.left;
    var oy = clientY === undefined ? sc.clientHeight / 2 : clientY - r.top;
    var px = (sc.scrollLeft + ox) / z, py = (sc.scrollTop + oy) / z;
    z = Math.max(Math.min(fitLevel(), 1), Math.min(ZOOM_MAX, nz));
    apply();
    sc.scrollLeft = px * z - ox;
    sc.scrollTop = py * z - oy;
  }

  // ---- gestures: pinch, two-finger pan, double-tap ---------------------------------------------------
  function two(e) {
    var a = e.touches[0], b = e.touches[1];
    return { d: Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY) || 1, x: (a.clientX + b.clientX) / 2, y: (a.clientY + b.clientY) / 2 };
  }
  function initGestures() {
    var sc = $("board-scroll");
    sc.addEventListener("touchstart", function (e) {
      if (e.touches.length !== 2) return;
      var t = two(e);
      pinch = { d: t.d, z: z, x0: t.x, y0: t.y, x: t.x, y: t.y, on: false };
    }, { passive: true });
    sc.addEventListener("touchmove", function (e) {
      if (!pinch || e.touches.length !== 2) return;
      e.preventDefault();   // two fingers: no page scroll or browser zoom while they are down
      var t = two(e);
      if (!pinch.on && Math.abs(t.d - pinch.d) < 12 && Math.hypot(t.x - pinch.x0, t.y - pinch.y0) < 12) return;   // still a two-finger tap (undo)
      pinch.on = true;
      zoomAt(pinch.z * t.d / pinch.d, t.x, t.y);
      sc.scrollLeft -= t.x - pinch.x;
      sc.scrollTop -= t.y - pinch.y;
      pinch.x = t.x;
      pinch.y = t.y;
    }, { passive: false });
    function end(e) { if (!e.touches.length) pinch = null; }   // kept until every finger is up, so app.js never reads it as a tap
    sc.addEventListener("touchend", end);
    sc.addEventListener("touchcancel", end);
    // double-tap on the board (not on a pin or a switch, and not while a wire is in hand) fits it
    $("board-holder").addEventListener("click", function (e) {
      var v = view();
      if (desktop() || !v || v.armed || v.target || (e.target.closest && e.target.closest("[data-pin],[data-flip]"))) { lastTap = null; return; }
      if (lastTap && e.timeStamp - lastTap.t < 350 && Math.hypot(e.clientX - lastTap.x, e.clientY - lastTap.y) < 30) {
        lastTap = null;
        setFit(true);
      } else lastTap = { t: e.timeStamp, x: e.clientX, y: e.clientY };
    });
  }

  function onKey(e) {
    if (desktop() || e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.target && /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) return;
    if (document.querySelector("[role='dialog']:not([hidden])")) return;
    if (e.key === "+" || e.key === "=") { e.preventDefault(); zoomAt(z * 1.25); }
    else if (e.key === "-") { e.preventDefault(); zoomAt(z * 0.8); }
    else if (e.key === "0") { e.preventDefault(); setFit(true); }
  }

  function init() {
    initGestures();
    $("zoom-in-button").addEventListener("click", function () { zoomAt(z * 1.25); });
    $("zoom-out-button").addEventListener("click", function () { zoomAt(z * 0.8); });
    $("lg-fit-btn").addEventListener("click", function () { setFit(!fitOn()); });
    document.addEventListener("keydown", onKey);
    document.addEventListener("lg:view", apply);
    window.addEventListener("resize", apply);
  }

  window.LogicGatesZoom = {
    pinching: function () { return Boolean(pinch && pinch.on); },
    get: function () { return z; },
    set: function (nz) { z = nz; apply(); },
    apply: apply,
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
