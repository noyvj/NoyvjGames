/* Last Line: zoom and pan for the garden (Desktop: wheel, drag, minimap; phone: pinch, two fingers, double tap). View only: nothing here
   changes the run. The buttons and keys do the same jobs as every gesture. */
(function () {
  "use strict";

  var A = window.LastLineApp;
  var $ = A.$;
  var MAX = 4;
  var view = $("board-view"), stage = $("board-stage"), mini = $("minimap");
  var z = 1, tx = 0, ty = 0;
  var lastSize = 0, lastSeed = "";

  function enabled() { return A.isPc || A.isPhone(); }
  function width() { return stage.offsetWidth; }
  function cellPx() { return width() / A.view.board.size; }

  function clamp() {
    var w = width(), vw = view.clientWidth, vh = view.clientHeight, s = w * z;
    tx = s <= vw ? (vw - s) / 2 : Math.min(0, Math.max(vw - s, tx));
    ty = s <= vh ? (vh - s) / 2 : Math.min(0, Math.max(vh - s, ty));
  }

  function apply() {
    var zoomed = z > 1.001;
    view.classList.toggle("zoomed", zoomed);
    clamp();
    stage.style.transform = zoomed ? "translate(" + tx.toFixed(1) + "px," + ty.toFixed(1) + "px) scale(" + z.toFixed(3) + ")" : "";
    var hidden = !zoomed || !enabled();
    var opened = mini.hasAttribute("hidden") && !hidden;     // an SVG element has no .hidden property
    mini.toggleAttribute("hidden", hidden);
    $("zoom-out-button").disabled = !zoomed;
    $("zoom-fit-button").disabled = !zoomed;
    $("zoom-in-button").disabled = z >= MAX - 0.001;
    if (opened) drawMap();
    else if (!hidden) drawFrame();
    if (A.hideCard) A.hideCard();
  }

  // Zoom to `next`, keeping the point (px, py) of the view where it is (the middle if none is given).
  function zoomTo(next, px, py) {
    next = Math.max(1, Math.min(MAX, next));
    if (px === undefined) { px = view.clientWidth / 2; py = view.clientHeight / 2; }
    var mx = (px - tx) / z, my = (py - ty) / z;
    z = next;
    tx = px - mx * z;
    ty = py - my * z;
    apply();
  }
  function panBy(dx, dy) { tx += dx; ty += dy; apply(); }
  function fit() { z = 1; tx = ty = 0; apply(); }
  // Put a spot of the garden (in cells) in the middle of the view.
  function centreAt(x, y) {
    if (z <= 1.001) z = 2;
    apply();                                   // the view may grow when zoomed, so measure after
    tx = view.clientWidth / 2 - x * cellPx() * z;
    ty = view.clientHeight / 2 - y * cellPx() * z;
    apply();
  }
  function centreTower() {
    var size = A.view.board.size;
    centreAt(A.view.board.tower % size + 0.5, Math.floor(A.view.board.tower / size) + 0.5);
  }
  function towerCentred() {
    var size = A.view.board.size, c = A.view.board.tower;
    var x = (c % size + 0.5) * cellPx() * z + tx, y = (Math.floor(c / size) + 0.5) * cellPx() * z + ty;
    return Math.abs(x - view.clientWidth / 2) < cellPx() && Math.abs(y - view.clientHeight / 2) < cellPx();
  }
  A.zoom = { level: function () { return z; }, to: zoomTo, pan: panBy, fit: fit, centreTower: centreTower, centreAt: centreAt, towerCentred: towerCentred };

  // ---- the minimap: hedge as a dark mass, plinths as squares, gates as circles, the tower as a diamond, the view as a frame --------
  var frame = null;
  function drawMap() {
    var v = A.view, size = v.board.size, codes = A.shownCodes || v.board.cells, hedge = "";
    mini.setAttribute("viewBox", "0 0 " + size + " " + size);
    mini.textContent = "";
    for (var i = 0; i < codes.length; i++) {
      if (codes[i] === "#" || codes[i] === "w") hedge += "M" + (i % size) + " " + Math.floor(i / size) + "h1v1h-1z";
    }
    A.svg(mini, "rect", { x: 0, y: 0, width: size, height: size, class: "mini-ground" });
    A.svg(mini, "path", { d: hedge, class: "mini-hedge" });
    v.pads.forEach(function (p) { A.svg(mini, "rect", { x: p.x, y: p.y, width: 1, height: 1, class: "mini-pad" + (p.tower ? " built" : "") }); });
    v.board.gates.forEach(function (g) { A.svg(mini, "circle", { cx: g.x + 0.5, cy: g.y + 0.5, r: 0.9, class: "mini-gate" }); });
    var t = v.board.tower, x = t % size + 0.5, y = Math.floor(t / size) + 0.5;
    A.svg(mini, "path", { d: "M" + x + " " + (y - 1.3) + "l1.3 1.3l-1.3 1.3l-1.3 -1.3z", class: "mini-tower" });
    frame = A.svg(mini, "rect", { class: "mini-frame" });
    drawFrame();
  }
  function drawFrame() {
    if (!frame || !A.view) return;
    var c = cellPx() * z;
    if (!c) return;
    frame.setAttribute("x", -tx / c);
    frame.setAttribute("y", -ty / c);
    frame.setAttribute("width", view.clientWidth / c);
    frame.setAttribute("height", view.clientHeight / c);
  }
  function miniGo(e) {
    var r = mini.getBoundingClientRect(), size = A.view.board.size;
    centreAt((e.clientX - r.left) / r.width * size, (e.clientY - r.top) / r.height * size);
  }
  mini.addEventListener("pointerdown", function (e) {
    e.preventDefault();
    e.stopPropagation();
    try { mini.setPointerCapture(e.pointerId); } catch (err) { /* synthetic events */ }
    miniGo(e);
  });
  mini.addEventListener("pointermove", function (e) { if (e.buttons) miniGo(e); });

  // ---- mouse (Desktop): wheel zooms at the cursor, drag moves the view ----------------------------------------------------------
  var drag = null, swallow = false;
  A.swallowClick = function () {
    swallow = true;
    setTimeout(function () { swallow = false; }, 60);
  };
  view.addEventListener("click", function (e) {
    if (swallow) { swallow = false; e.stopPropagation(); e.preventDefault(); }
  }, true);

  if (A.isPc) {
    view.addEventListener("wheel", function (e) {
      var next = z * Math.exp(-e.deltaY * (e.deltaMode === 1 ? 0.05 : 0.0016));
      if (z <= 1.001 && next <= 1) return;           // nothing to do: let the page scroll
      e.preventDefault();
      var r = view.getBoundingClientRect();
      zoomTo(next, e.clientX - r.left, e.clientY - r.top);
    }, { passive: false });
    view.addEventListener("pointerdown", function (e) {
      if (e.pointerType !== "mouse" || z <= 1.001 || e.target.closest("#minimap")) return;
      if (e.button === 1 || e.button === 0 && !e.shiftKey) drag = { x: e.clientX, y: e.clientY, moved: false, id: e.pointerId };
      if (e.button === 1) e.preventDefault();
    });
    view.addEventListener("pointermove", function (e) {
      if (!drag || e.pointerId !== drag.id) return;
      if (!drag.moved && Math.abs(e.clientX - drag.x) + Math.abs(e.clientY - drag.y) < 6) return;
      if (!drag.moved) {
        drag.moved = true;
        view.classList.add("dragging");
        try { view.setPointerCapture(e.pointerId); } catch (err) { /* synthetic events */ }
      }
      panBy(e.clientX - drag.x, e.clientY - drag.y);
      drag.x = e.clientX;
      drag.y = e.clientY;
    });
    ["pointerup", "pointercancel"].forEach(function (name) {
      view.addEventListener(name, function (e) {
        if (!drag || e.pointerId !== drag.id) return;
        if (drag.moved) A.swallowClick();
        drag = null;
        view.classList.remove("dragging");
      });
    });
  }

  // ---- touch (phone): pinch zooms, two fingers move the view, a double tap on empty garden centres the tower, then fits. One finger stays the page's ----
  var pinch = null, lastTap = null;
  function spread(t) {
    var r = view.getBoundingClientRect();
    return { d: Math.max(1, Math.hypot(t[0].clientX - t[1].clientX, t[0].clientY - t[1].clientY)),
      x: (t[0].clientX + t[1].clientX) / 2 - r.left, y: (t[0].clientY + t[1].clientY) / 2 - r.top };
  }
  view.addEventListener("touchstart", function (e) {
    if (!A.isPhone() || e.touches.length !== 2) return;
    e.preventDefault();
    pinch = spread(e.touches);
    lastTap = null;
  }, { passive: false });
  view.addEventListener("touchmove", function (e) {
    if (!pinch || e.touches.length < 2) return;
    e.preventDefault();
    var now = spread(e.touches);
    panBy(now.x - pinch.x, now.y - pinch.y);
    zoomTo(z * now.d / pinch.d, now.x, now.y);
    pinch = now;
  }, { passive: false });
  ["touchend", "touchcancel"].forEach(function (name) {
    view.addEventListener(name, function (e) {
      if (!pinch || e.touches.length >= 2) return;
      pinch = null;
      A.swallowClick();
    });
  });
  // One finger across the garden flips between it as it stands and the maze the next wave will walk (left: next, right: back). Looking
  // only; the Next maze button does the same. Up and down still scroll the page.
  var swipe = null;
  view.addEventListener("touchstart", function (e) {
    swipe = A.isPhone() && e.touches.length === 1 && !e.target.closest("#minimap")
      ? { x: e.touches[0].clientX, y: e.touches[0].clientY } : null;
  }, { passive: true });
  view.addEventListener("touchend", function (e) {
    if (!swipe || e.touches.length || !A.view || A.replay) return;
    var dx = e.changedTouches[0].clientX - swipe.x, dy = e.changedTouches[0].clientY - swipe.y;
    swipe = null;
    if (Math.abs(dx) < 50 || Math.abs(dx) < 2 * Math.abs(dy)) return;
    A.swallowClick();
    lastTap = null;
    A.setPreview(dx < 0);
  });
  view.addEventListener("touchcancel", function () { swipe = null; });

  // Zoomed in: the first double tap brings the tower to the middle; with the tower already there, it fits the whole garden.
  function doubleTap() {
    if (z <= 1.001) return;
    if (towerCentred()) {
      fit();
      A.announce("The whole garden.");
    } else {
      centreTower();
      A.announce("Centred on the tower. Double tap again to see the whole garden.");
    }
  }
  view.addEventListener("click", function (e) {
    if (!A.isPhone() || e.defaultPrevented || e.target.closest("button[data-cell], #minimap") || A.nearestPad(e.clientX, e.clientY) !== null) return;
    var tap = { t: e.timeStamp, x: e.clientX, y: e.clientY };
    if (lastTap && tap.t - lastTap.t < 350 && Math.hypot(tap.x - lastTap.x, tap.y - lastTap.y) < 40) {
      lastTap = null;
      doubleTap();
    } else {
      lastTap = tap;
    }
  });

  $("zoom-in-button").addEventListener("click", function () { zoomTo(z * 1.4); });
  $("zoom-out-button").addEventListener("click", function () { zoomTo(z / 1.4); });
  $("zoom-fit-button").addEventListener("click", fit);
  $("zoom-tower-button").addEventListener("click", centreTower);
  document.addEventListener("keydown", function (e) {
    if (e.defaultPrevented || A.keysBusy(e) || !enabled()) return;
    var move = e.shiftKey && { ArrowUp: [0, 1], ArrowDown: [0, -1], ArrowLeft: [1, 0], ArrowRight: [-1, 0] }[e.key];
    if (e.key === "+" || e.key === "=") zoomTo(z * 1.4);
    else if (e.key === "-") zoomTo(z / 1.4);
    else if (e.key === "0") fit();
    else if (e.key.toLowerCase() === "t") centreTower();
    else if (move && z > 1.001) panBy(move[0] * 60, move[1] * 60);
    else return;
    e.preventDefault();
  }, true);
  window.addEventListener("resize", function () { if (A.view) { if (!enabled()) z = 1; apply(); } });

  A.renderers.push(function () {
    var v = A.view;
    if (v.board.size !== lastSize || v.run.seed !== lastSeed) {
      lastSize = v.board.size;
      lastSeed = v.run.seed;
      fit();
    }
    apply();
    if (!mini.hasAttribute("hidden")) drawMap();
  });
})();
