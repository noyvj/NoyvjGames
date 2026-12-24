/* Dead Reckoning -- looking around the chart. Loaded after app.js.
   Desktop page (R4-DEPC-2): mouse wheel zooms toward the cursor, dragging pans, + and - zoom, C recentres, and a scale bar stays in view.
   Phone layout (R4-DEMO-2): two fingers pinch to zoom, one finger drags the zoomed chart. Every gesture has a button, and a focused chart
   takes the arrow keys, + - and Home. It only changes the SVG's viewBox: the chart is still the engine's own drawing, and taps are converted
   through the SVG's screen matrix, so the ruler and measuring keep working at any zoom. Nothing animates. */
(function () {
  "use strict";
  var app = window.DeadReckoningApp;
  var PC = window.NOYVJ_LAYOUT === "pc";
  var PHONE = window.matchMedia("(max-width: 640px), (orientation: landscape) and (max-height: 500px)");
  var MIN = 1, MAX = 6, STEP = 1.35;
  var zoom = 1, cx = null, cy = null, chartId = null;
  var holder = document.getElementById("chart-holder");
  var tools = document.getElementById("chart-tools");
  var pointers = {};        // active pointers on the chart: id -> {x, y}
  var drag = null;          // the one-pointer pan in progress
  var pinch = null;
  var moved = false;        // the gesture moved the view, so the click that follows it is not a tap

  function isPhone() { return !PC && PHONE.matches; }
  function on() { return PC || isPhone(); }
  function svg() { return holder.querySelector("svg.dr-chart"); }
  function base(s) {
    if (!s.getAttribute("data-base")) s.setAttribute("data-base", s.getAttribute("viewBox"));
    var p = s.getAttribute("data-base").split(" ").map(Number);
    return { w: p[2], h: p[3] };
  }
  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }

  function apply() {
    var s = svg();
    if (!s) return;
    var b = base(s);
    if (!on()) zoom = 1;
    var w = b.w / zoom, h = b.h / zoom;
    if (cx === null) { cx = b.w / 2; cy = b.h / 2; }
    cx = clamp(cx, w / 2, b.w - w / 2);
    cy = clamp(cy, h / 2, b.h - h / 2);
    s.setAttribute("viewBox", zoom === 1 ? s.getAttribute("data-base") : [cx - w / 2, cy - h / 2, w, h].join(" "));
    holder.classList.toggle("view-on", on());
    holder.classList.toggle("zoomed", zoom > 1);
    drawScale(s);
  }

  // A scale bar that stays put while the chart moves under it: the longest round distance that fits in about 110 pixels.
  function drawScale(s) {
    var bar = holder.querySelector(".view-scale");
    var view = app.view();
    var m = s.getScreenCTM();
    if (!on() || !view || !m) { if (bar) bar.remove(); return; }
    if (!bar) {
      bar = document.createElement("div");
      bar.className = "view-scale";
      bar.setAttribute("role", "img");
      bar.appendChild(document.createElement("i"));
      bar.appendChild(document.createElement("span"));
      holder.appendChild(bar);
    }
    var perNm = view.frame.s * Math.abs(m.a);
    var nm = [20, 10, 5, 2, 1, 0.5].filter(function (n) { return n * perNm <= 110; })[0] || 0.5;
    bar.firstChild.style.width = Math.round(nm * perNm) + "px";
    bar.lastChild.textContent = nm + " nm";
    bar.setAttribute("aria-label", "Scale bar, " + nm + " nautical miles at this zoom");
  }

  function userPoint(clientX, clientY) {
    var s = svg(), m = s && s.getScreenCTM();
    if (!m) return null;
    var p = s.createSVGPoint();
    p.x = clientX;
    p.y = clientY;
    return p.matrixTransform(m.inverse());
  }

  // Zoom by a factor keeping the point under (clientX, clientY) where it is; without one, about the middle of the view.
  function zoomBy(factor, clientX, clientY) {
    if (!svg()) return;
    var next = clamp(zoom * factor, MIN, MAX);
    if (next === zoom) return;
    var at = clientX === undefined ? null : userPoint(clientX, clientY);
    if (at && cx !== null) {
      cx = at.x + (cx - at.x) * zoom / next;
      cy = at.y + (cy - at.y) * zoom / next;
    }
    zoom = next;
    apply();
  }
  function panBy(dxScreen, dyScreen) {
    var s = svg(), m = s && s.getScreenCTM();
    if (!m || zoom === 1) return;
    cx -= dxScreen / m.a;
    cy -= dyScreen / m.d;
    apply();
  }
  function recentre() { zoom = 1; cx = cy = null; apply(); }

  // ---- the gestures ---------------------------------------------------------------------------------
  holder.addEventListener("wheel", function (e) {
    if (!PC || !svg()) return;
    e.preventDefault();
    zoomBy(e.deltaY < 0 ? STEP : 1 / STEP, e.clientX, e.clientY);
  }, { passive: false });

  function two() {
    var ids = Object.keys(pointers);
    var a = pointers[ids[0]], b = pointers[ids[1]];
    return { d: Math.hypot(a.x - b.x, a.y - b.y), x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
  }
  holder.addEventListener("pointerdown", function (e) {
    if (!on() || (e.pointerType === "mouse" && (!PC || e.button !== 0 || app.measureHeld()))) return;
    if (e.pointerType !== "mouse" && !isPhone()) return;
    if (e.isPrimary) { pointers = {}; moved = false; pinch = null; }
    pointers[e.pointerId] = { x: e.clientX, y: e.clientY };
    var n = Object.keys(pointers).length;
    drag = n === 1 ? { id: e.pointerId, x: e.clientX, y: e.clientY, live: false } : null;
    if (n === 2) { pinch = two(); moved = true; }
  });
  document.addEventListener("pointermove", function (e) {
    if (!pointers[e.pointerId]) return;
    pointers[e.pointerId] = { x: e.clientX, y: e.clientY };
    if (pinch && Object.keys(pointers).length === 2) {
      var now = two();
      if (pinch.d > 10 && now.d > 10) zoomBy(now.d / pinch.d, now.x, now.y);
      panBy(now.x - pinch.x, now.y - pinch.y);
      pinch = now;
      return;
    }
    if (!drag || e.pointerId !== drag.id) return;
    var dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    if (!drag.live && Math.hypot(dx, dy) < 6) return;
    drag.live = true;
    if (zoom === 1) return;                    // nothing to pan: a phone keeps scrolling the page
    moved = true;
    panBy(dx, dy);
    drag.x = e.clientX;
    drag.y = e.clientY;
  });
  function release(e) {
    delete pointers[e.pointerId];
    if (Object.keys(pointers).length < 2) pinch = null;
    if (drag && drag.id === e.pointerId) drag = null;
  }
  document.addEventListener("pointerup", release);
  document.addEventListener("pointercancel", release);
  // After a drag or pinch the browser still sends a click: stop it here, before the ruler sees it.
  holder.addEventListener("click", function (e) {
    if (moved) { e.stopImmediatePropagation(); moved = false; }
  }, true);

  // ---- buttons and keys ----------------------------------------------------------------------------
  function wireTools() {
    tools.querySelector("[data-view='in']").addEventListener("click", function () { zoomBy(STEP); });
    tools.querySelector("[data-view='out']").addEventListener("click", function () { zoomBy(1 / STEP); });
    tools.querySelector("[data-view='centre']").addEventListener("click", recentre);
  }
  function syncMode() {
    tools.hidden = !on();
    if (on()) {
      holder.setAttribute("tabindex", "0");
      holder.setAttribute("role", "group");
      holder.setAttribute("aria-label", "Chart view. Plus and minus zoom, arrow keys move, Home recentres.");
    } else {
      ["tabindex", "role", "aria-label"].forEach(function (a) { holder.removeAttribute(a); });
    }
    apply();
  }
  holder.addEventListener("keydown", function (e) {
    if (!on() || e.ctrlKey || e.metaKey || e.altKey) return;
    var pans = { ArrowLeft: [40, 0], ArrowRight: [-40, 0], ArrowUp: [0, 40], ArrowDown: [0, -40] };
    if (e.key === "+" || e.key === "=") zoomBy(STEP);
    else if (e.key === "-") zoomBy(1 / STEP);
    else if (e.key === "Home") recentre();
    else if (pans[e.key]) panBy(pans[e.key][0], pans[e.key][1]);
    else return;
    e.preventDefault();
    e.stopPropagation();
  });
  document.addEventListener("keydown", function (e) {
    if (!PC || e.ctrlKey || e.metaKey || e.altKey || (e.key !== "c" && e.key !== "C")) return;
    var t = e.target;
    if (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return;
    recentre();
  });

  // The paper chart is always the whole sea.
  window.addEventListener("beforeprint", function () {
    var s = svg();
    if (s && s.getAttribute("data-base")) s.setAttribute("viewBox", s.getAttribute("data-base"));
  });
  window.addEventListener("afterprint", apply);
  window.addEventListener("resize", apply);
  if (PHONE.addEventListener) PHONE.addEventListener("change", syncMode);

  wireTools();
  app.onRender(function (view) {
    if (view.chart.id !== chartId) { chartId = view.chart.id; zoom = 1; cx = cy = null; }
    apply();
  });
  syncMode();
  window.DeadReckoningView = { zoomBy: zoomBy, recentre: recentre, isPhone: isPhone, zoom: function () { return zoom; }, apply: apply };
})();
