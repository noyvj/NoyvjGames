/*
 * Canopy, phone forest (R4-CAMO-1). Only on narrow screens of the Classic page; no game state here.
 * The grid is wrapped in a scrolling viewport and sized so every plot fits a thumb. A pinch zooms, a two-finger
 * drag moves the view, and the - / Fit / + buttons do the same for a keyboard or a single finger. The grid's tiles
 * are rebuilt every second by game.py, so everything listens on the stable wrapper, not on the tiles.
 */
(function () {
  "use strict";

  var PHONE = window.matchMedia("(max-width: 640px)");
  var ZOOM_KEY = "canopy-phone-zoom";
  var GAP = 4;
  var THUMB = 48;
  var SMALLEST_TAP = 44; // a whole forest that already fits at this size needs no zoom
  var MAX_TILE = 100;

  var grid = document.getElementById("plot-grid");
  if (!grid || window.NOYVJ_LAYOUT === "pc") return;

  var tools = null;
  var viewport = null;
  var tile = readZoom(); // chosen tile size in px, or 0 for "the thumb default"

  function readZoom() {
    try {
      var value = parseFloat(window.localStorage.getItem(ZOOM_KEY));
      return value >= 0 && value <= MAX_TILE ? value : 0;
    } catch (e) {
      return 0;
    }
  }

  function writeZoom(value) {
    try { window.localStorage.setItem(ZOOM_KEY, String(value)); } catch (e) { /* storage off */ }
  }

  function columns() { return parseInt(grid.getAttribute("data-cols"), 10) || 6; }

  function fitTile() {
    var cols = columns();
    var width = viewport ? viewport.clientWidth : 0;
    return width ? (width - GAP * (cols - 1)) / cols : THUMB;
  }

  function tileSize() {
    var fit = fitTile();
    if (!tile) return fit >= SMALLEST_TAP ? fit : THUMB;
    return Math.max(fit, Math.min(MAX_TILE, tile));
  }

  function resize() {
    if (!viewport) return;
    var cols = columns();
    var size = tileSize();
    var wide = size > fitTile() + 0.5;
    grid.style.width = wide ? (size * cols + GAP * (cols - 1)) + "px" : "100%";
    viewport.classList.toggle("forest-viewport--zoomed", wide);
  }

  // Zooms to `size` px per plot, keeping the point (x, y) of the viewport where it is.
  function zoomTo(size, x, y) {
    var before = tileSize();
    var fit = fitTile();
    var next = Math.max(fit, Math.min(MAX_TILE, size));
    var px = x === undefined ? viewport.clientWidth / 2 : x;
    var py = y === undefined ? viewport.clientHeight / 2 : y;
    var scale = next / before;
    var left = (viewport.scrollLeft + px) * scale - px;
    var top = (viewport.scrollTop + py) * scale - py;
    tile = next;
    writeZoom(Math.round(next));
    resize();
    viewport.scrollLeft = left;
    viewport.scrollTop = top;
  }

  function button(label, name, onClick) {
    var el = document.createElement("button");
    el.type = "button";
    el.className = "secondary";
    el.textContent = label;
    el.setAttribute("aria-label", name);
    el.title = name;
    el.addEventListener("click", onClick);
    return el;
  }

  // --- touch gestures -------------------------------------------------------------------------------------------
  // game.py rebuilds the tiles every second and a removed tile keeps receiving its own touch events (which no longer
  // bubble to the viewport), so the move and end listeners go on the touched element itself.
  var pair = null; // the last two-finger position: midpoint and spread

  function measure(touches) {
    var a = touches[0];
    var b = touches[1];
    return {
      x: (a.clientX + b.clientX) / 2,
      y: (a.clientY + b.clientY) / 2,
      d: Math.max(1, Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY)),
    };
  }

  function pinch(e) {
    var mid = measure(e.touches);
    if (!pair) {
      pair = mid;
      pair.size = tileSize();
      pair.start = mid.d;
      return;
    }
    var box = viewport.getBoundingClientRect();
    var ratio = mid.d / pair.start;
    if (Math.abs(ratio - 1) > 0.03) zoomTo(pair.size * ratio, mid.x - box.left, mid.y - box.top);
    viewport.scrollLeft -= mid.x - pair.x;
    viewport.scrollTop -= mid.y - pair.y;
    pair.x = mid.x;
    pair.y = mid.y;
  }

  function onTouchStart(e) {
    var target = e.target;
    if (e.touches.length > 1) {
      pair = null;
      if (e.touches.length === 2) pinch(e);
    }
    if (target.canopyWatched) return;
    target.canopyWatched = true;
    function move(ev) {
      if (!viewport) return;
      if (ev.touches.length === 2) {
        if (ev.cancelable) ev.preventDefault(); // a second finger must not start the browser's own scroll
        pinch(ev);
      }
    }
    function end(ev) {
      if (ev.touches.length < 2) pair = null;
      target.canopyWatched = false;
      target.removeEventListener("touchmove", move);
      target.removeEventListener("touchend", end);
      target.removeEventListener("touchcancel", end);
    }
    target.addEventListener("touchmove", move, { passive: false });
    target.addEventListener("touchend", end);
    target.addEventListener("touchcancel", end);
  }

  function mount() {
    if (viewport) return;
    tools = document.createElement("div");
    tools.id = "forest-tools";
    tools.className = "forest-tools";
    tools.setAttribute("role", "group");
    tools.setAttribute("aria-label", "Forest view");
    tools.appendChild(button("\u2212", "Zoom out", function () { zoomTo(tileSize() / 1.25); }));
    tools.appendChild(button("Fit", "Fit the whole forest", function () { zoomTo(fitTile()); }));
    tools.appendChild(button("+", "Zoom in", function () { zoomTo(tileSize() * 1.25); }));
    viewport = document.createElement("div");
    viewport.id = "forest-viewport";
    viewport.className = "forest-viewport";
    grid.parentNode.insertBefore(tools, grid);
    grid.parentNode.insertBefore(viewport, grid);
    viewport.appendChild(grid);
    viewport.addEventListener("touchstart", onTouchStart, { passive: true });
    document.documentElement.classList.add("canopy-phone-forest");
    resize();
    window.dispatchEvent(new CustomEvent("canopy-forest-mounted", { detail: { tools: tools, viewport: viewport } }));
  }

  function unmount() {
    if (!viewport) return;
    viewport.parentNode.insertBefore(grid, viewport);
    viewport.remove();
    tools.remove();
    viewport = null;
    tools = null;
    pair = null;
    grid.style.width = "";
    document.documentElement.classList.remove("canopy-phone-forest");
  }

  function apply() {
    if (PHONE.matches) mount(); else unmount();
  }

  new MutationObserver(resize).observe(grid, { childList: true });
  window.addEventListener("resize", resize);
  PHONE.addEventListener("change", apply);
  apply();
})();
