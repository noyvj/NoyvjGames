/* Logic Gates, Desktop page only (R4-LGPC-2): the mouse wheel zooms the board, a drag on empty space pans it, and a minimap
   shows where you are on the big computer levels. The SVG keeps its natural width and height attributes; the zoom sets its CSS
   size and #board-scroll (a native scroller) does the panning, so arrow keys and the scrollbars keep working. Nothing is saved.
   The buttons above the board and the + - 0 keys do the same without a mouse. */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc") return;
  var MAX = 3, MAP_W = 200;
  var z = 1, fit = false, drag = null, swallow = false, over = null;

  function $(id) { return document.getElementById(id); }
  function el(tag, attrs, text) {
    var node = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) { node.setAttribute(k, attrs[k]); });
    if (text) node.textContent = text;
    return node;
  }
  function view() { return window.LogicGatesPage ? window.LogicGatesPage.view() : null; }
  function natural() {
    var s = $("lg-board");
    return s ? { w: parseFloat(s.getAttribute("width")) || 1, h: parseFloat(s.getAttribute("height")) || 1 } : null;
  }
  function fitLevel() {
    var n = natural(), sc = $("board-scroll");
    if (!n || !sc.clientWidth) return 1;
    return Math.max(0.2, Math.min(1, (sc.clientWidth - 12) / n.w, (sc.clientHeight - 12) / n.h));
  }
  function apply() {
    var s = $("lg-board"), n = natural();
    if (!s) return;
    if (fit) z = fitLevel();
    z = Math.max(Math.min(fitLevel(), 1), Math.min(MAX, z));
    s.style.width = z === 1 ? "" : Math.round(n.w * z) + "px";
    s.style.height = z === 1 ? "" : Math.round(n.h * z) + "px";
    $("lg-desk-zoom").textContent = Math.round(z * 100) + "%";
    minimap();
  }
  function zoomAt(nz, clientX, clientY) {
    var sc = $("board-scroll");
    if (!$("lg-board")) return;
    fit = false;
    var r = sc.getBoundingClientRect();
    var ox = clientX === undefined ? sc.clientWidth / 2 : clientX - r.left;
    var oy = clientY === undefined ? sc.clientHeight / 2 : clientY - r.top;
    var px = (sc.scrollLeft + ox) / z, py = (sc.scrollTop + oy) / z;
    z = Math.max(Math.min(fitLevel(), 1), Math.min(MAX, nz));
    apply();
    sc.scrollLeft = px * z - ox;
    sc.scrollTop = py * z - oy;
    minimap();
  }
  function fitAll() { fit = true; apply(); var sc = $("board-scroll"); sc.scrollLeft = 0; sc.scrollTop = 0; minimap(); }

  // A point on the screen as a point on the drawing (the units of the SVG's viewBox).
  function toBoard(clientX, clientY) {
    var s = $("lg-board");
    if (!s) return null;
    var r = s.getBoundingClientRect(), box = s.viewBox.baseVal;
    return { x: (clientX - r.left) * box.width / r.width, y: (clientY - r.top) * box.height / r.height };
  }

  // ---- minimap ---------------------------------------------------------------------------------------
  function minimap() {
    var map = $("lg-minimap"), sc = $("board-scroll"), v = view();
    if (!map || !v || !$("lg-board")) return;
    var big = sc.scrollWidth > sc.clientWidth + 4 || sc.scrollHeight > sc.clientHeight + 4;
    map.hidden = !big;
    if (!big) return;
    var copy = $("lg-minimap-board");
    if (copy.dataset.signature !== v.svg) {
      copy.innerHTML = v.svg.replace(/ (id|aria-labelledby|data-pin|data-flip|data-chip)="[^"]*"/g, "");   // the engine's own markup, made inert
      copy.dataset.signature = v.svg;
    }
    var k = MAP_W / sc.scrollWidth, box = $("lg-minimap-view").style;
    box.left = Math.round(sc.scrollLeft * k) + "px";
    box.top = Math.round(sc.scrollTop * k) + "px";
    box.width = Math.round(sc.clientWidth * k) + "px";
    box.height = Math.round(sc.clientHeight * k) + "px";
    var drawing = copy.querySelector("svg");
    drawing.style.width = Math.round((natural().w * z) * k) + "px";
    drawing.style.height = Math.round((natural().h * z) * k) + "px";
    map.style.height = Math.min(150, Math.round(sc.scrollHeight * k)) + "px";
    map.style.top = (sc.offsetTop + sc.clientHeight - map.offsetHeight - 6) + "px";
    map.style.left = (sc.offsetLeft + sc.clientWidth - map.offsetWidth - 6) + "px";
  }
  function mapGo(e) {
    var r = $("lg-minimap").getBoundingClientRect(), sc = $("board-scroll"), k = MAP_W / sc.scrollWidth;
    sc.scrollLeft = (e.clientX - r.left) / k - sc.clientWidth / 2;
    sc.scrollTop = (e.clientY - r.top) / k - sc.clientHeight / 2;
  }

  // ---- build and listen ------------------------------------------------------------------------------
  function build() {
    var sc = $("board-scroll"), panel = $("board-panel");
    var bar = el("div", { id: "lg-zoom-bar", "class": "lg-zoom-bar", role: "group", "aria-label": "Board zoom" });
    var out = el("button", { type: "button", id: "lg-desk-zoom-out", "aria-label": "Zoom out", title: "Zoom out (-)" }, "\u2212");
    var label = el("span", { id: "lg-desk-zoom", "class": "lg-zoom-level", "aria-live": "polite" }, "100%");
    var into = el("button", { type: "button", id: "lg-desk-zoom-in", "aria-label": "Zoom in", title: "Zoom in (+)" }, "+");
    var all = el("button", { type: "button", id: "lg-desk-fit", title: "Show the whole board (0, or double-click empty space)" }, "Whole board");
    out.addEventListener("click", function () { zoomAt(z * 0.8); });
    into.addEventListener("click", function () { zoomAt(z * 1.25); });
    all.addEventListener("click", fitAll);
    bar.append(out, label, into, all, el("span", { "class": "note" }, "Wheel zooms, drag empty space to move"));
    panel.insertBefore(bar, sc);
    var map = el("div", { id: "lg-minimap", "class": "lg-minimap", "aria-hidden": "true", hidden: "" });
    map.append(el("div", { id: "lg-minimap-board" }), el("div", { id: "lg-minimap-view", "class": "lg-minimap-view" }));
    panel.appendChild(map);
    map.addEventListener("pointerdown", function (e) {
      e.preventDefault();
      try { map.setPointerCapture(e.pointerId); } catch (err) { /* synthetic events */ }
      mapGo(e);
    });
    map.addEventListener("pointermove", function (e) { if (e.buttons & 1) mapGo(e); });
    sc.addEventListener("scroll", minimap);

    sc.addEventListener("wheel", function (e) {
      if (e.shiftKey) return;            // Shift+wheel keeps scrolling sideways
      e.preventDefault();
      zoomAt(z * (e.deltaY < 0 ? 1.25 : 0.8), e.clientX, e.clientY);
    }, { passive: false });

    sc.addEventListener("pointerdown", function (e) {
      swallow = false;
      if (e.pointerType === "touch") return;                              // a finger scrolls natively
      var busy = e.target.closest && e.target.closest("[data-pin],[data-flip],[data-chip]");
      if (e.button === 1 || (e.button === 0 && !busy && !e.shiftKey && !e.defaultPrevented)) {
        drag = { id: e.pointerId, x: e.clientX, y: e.clientY, moved: false };
        if (e.button === 1) e.preventDefault();
      }
    });
    sc.addEventListener("pointermove", function (e) {
      over = { x: e.clientX, y: e.clientY };
      if (!drag || drag.id !== e.pointerId) return;
      var dx = e.clientX - drag.x, dy = e.clientY - drag.y;
      if (!drag.moved && Math.abs(dx) + Math.abs(dy) < 6) return;
      if (!drag.moved) {
        drag.moved = true;
        sc.classList.add("lg-panning");
        try { sc.setPointerCapture(e.pointerId); } catch (err) { /* synthetic events */ }
      }
      sc.scrollLeft -= dx;
      sc.scrollTop -= dy;
      drag.x = e.clientX;
      drag.y = e.clientY;
    });
    function end() {
      if (drag && drag.moved) swallow = true;           // the click that ends a pan picks nothing
      drag = null;
      sc.classList.remove("lg-panning");
    }
    sc.addEventListener("pointerup", end);
    sc.addEventListener("pointercancel", end);
    sc.addEventListener("pointerleave", function () { over = null; });
    sc.addEventListener("click", function (e) {
      if (!swallow) return;
      swallow = false;
      e.stopImmediatePropagation();
      e.preventDefault();
    }, true);
    sc.addEventListener("dblclick", function (e) {
      if (e.target.closest && e.target.closest("[data-pin],[data-flip],[data-chip]")) return;
      e.preventDefault();
      fitAll();
    });
    document.addEventListener("lg:view", apply);
    window.addEventListener("resize", apply);

    var keys = window.LogicGatesKeys;
    keys.add("zoom-in", "Zoom in", ["+", "="], function () { zoomAt(z * 1.25); });
    keys.add("zoom-out", "Zoom out", ["-"], function () { zoomAt(z * 0.8); });
    keys.add("zoom-fit", "Show the whole board", ["0"], fitAll);
  }

  window.LogicGatesBoard = {
    toBoard: toBoard,
    pointer: function () { return over; },          // the mouse, while it is over the board
    get: function () { return z; },
  };
  build();
})();
