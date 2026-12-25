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

  function python(name, arg) {
    var fn = window.pyodide && window.pyodide.globals.get(name);
    if (!fn) return undefined;
    return arg === undefined ? fn() : fn(arg);
  }

  // The "Stop queue" button only shows while something is waiting.
  function syncQueueButton() {
    if (!tools) return;
    var waiting = grid.querySelectorAll(".plot-tend-queued").length;
    var stop = tools.querySelector("#tend-queue-stop");
    stop.hidden = waiting === 0;
    stop.textContent = "Stop queue (" + waiting + ")";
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

  // R4-CAMO-2: a left-to-right swipe along one row queues Tend on each plot the finger crosses. Only that
  // direction commits (scrolling and leftward drags never do), and coming back to the start cancels it.
  var swipe = null;

  function tileAt(x, y) {
    var el = document.elementFromPoint(x, y);
    var found = el && el.closest ? el.closest(".plot-tile") : null;
    if (!found || found.parentNode !== grid) return null;
    var match = /^plot-(\d+)$/.exec(found.id);
    return match ? Number(match[1]) : null;
  }

  function paintSwipe() {
    Array.prototype.forEach.call(grid.children, function (el) { el.classList.remove("plot-swiped"); });
    if (!swipe || !swipe.active) return;
    for (var i = swipe.first; i <= swipe.last; i += 1) {
      var el = document.getElementById("plot-" + i);
      if (el) el.classList.add("plot-swiped");
    }
  }

  function swipeMove(t) {
    var dx = t.clientX - swipe.x;
    var dy = t.clientY - swipe.y;
    if (!swipe.active) {
      if (dx < -14 || Math.abs(dy) > 14) swipe = null; // scrolling or a leftward drag: not a watering swipe
      else if (dx > 14 && dx > 1.5 * Math.abs(dy)) swipe.active = true;
      if (!swipe || !swipe.active) return;
    }
    var index = tileAt(t.clientX, swipe.y);
    var cols = columns();
    if (index !== null && Math.floor(index / cols) === Math.floor(swipe.first / cols) && index >= swipe.first) {
      swipe.last = index;
    }
    paintSwipe();
  }

  function swipeEnd(t) {
    var done = swipe;
    swipe = null;
    paintSwipe();
    if (!done || !done.active) return;
    swallowClick();
    if (!t || t.clientX - done.x < 14) return;
    var list = [];
    for (var i = done.first; i <= done.last; i += 1) list.push(i);
    python("queue_tend", list.join(","));
  }

  // A swipe must not also select the plot it started on.
  function swallowClick() {
    function stop(ev) { ev.stopPropagation(); ev.preventDefault(); }
    viewport.addEventListener("click", stop, true);
    window.setTimeout(function () { if (viewport) viewport.removeEventListener("click", stop, true); }, 350);
  }

  function onTouchStart(e) {
    var target = e.target;
    if (e.touches.length > 1) {
      pair = null;
      swipe = null;
      paintSwipe();
      if (e.touches.length === 2) pinch(e);
    } else {
      var touched = e.touches[0];
      var index = tileAt(touched.clientX, touched.clientY);
      swipe = index === null ? null : { x: touched.clientX, y: touched.clientY, first: index, last: index, active: false };
    }
    if (target.canopyWatched) return;
    target.canopyWatched = true;
    function move(ev) {
      if (!viewport) return;
      if (ev.touches.length === 2) {
        if (ev.cancelable) ev.preventDefault(); // a second finger must not start the browser's own scroll
        pinch(ev);
      } else if (swipe && ev.touches.length === 1) {
        swipeMove(ev.touches[0]);
        if (swipe && swipe.active && ev.cancelable) ev.preventDefault();
      }
    }
    function end(ev) {
      if (ev.touches.length < 2) pair = null;
      if (ev.touches.length === 0) swipeEnd(ev.type === "touchend" ? ev.changedTouches[0] : null);
      target.canopyWatched = false;
      target.removeEventListener("touchmove", move);
      target.removeEventListener("touchend", end);
      target.removeEventListener("touchcancel", end);
    }
    target.addEventListener("touchmove", move, { passive: false });
    target.addEventListener("touchend", end);
    target.addEventListener("touchcancel", end);
  }

  // --- R4-CAMO-10: pull down on the handle above the forest for Tend All ------------------------------------------
  // A pull only opens the question: the queue is started by a tap (a swipe downwards must never spend anything).
  var pull = null;
  var allBox = null;

  function closeAll() {
    if (!allBox) return;
    allBox.remove();
    allBox = null;
    document.removeEventListener("keydown", allKey, true);
    if (pull) pull.focus({ preventScroll: true });
  }

  function allKey(e) {
    if (e.key !== "Escape") return;
    e.preventDefault();
    e.stopPropagation();
    closeAll();
  }

  function askTendAll() {
    if (allBox) return;
    allBox = document.createElement("div");
    allBox.id = "tend-all-sheet";
    allBox.className = "tend-all-sheet";
    allBox.setAttribute("role", "dialog");
    allBox.setAttribute("aria-label", "Tend all");
    var text = document.createElement("p");
    text.setAttribute("role", "status");
    text.textContent = "Tend every standing plot, one after another?";
    var go = button("Tend all", "Queue Tend on every standing plot", function () {
      text.textContent = String(python("queue_tend_all") || "The forest is still loading.");
      go.hidden = true;
      cancel.textContent = "Done";
      cancel.setAttribute("aria-label", "Close");
      cancel.focus();
    });
    var cancel = button("Not now", "Close without queueing anything", closeAll);
    allBox.appendChild(text);
    allBox.appendChild(go);
    allBox.appendChild(cancel);
    document.body.appendChild(allBox);
    document.addEventListener("keydown", allKey, true);
    go.focus();
  }

  function pullHandle() {
    var handle = button("\u2b07 Pull down: Tend all", "Tend all standing plots", askTendAll);
    handle.id = "tend-all-pull";
    handle.className = "secondary tend-all-pull";
    var startY = null;
    handle.addEventListener("touchstart", function (e) { startY = e.touches[0].clientY; }, { passive: true });
    handle.addEventListener("touchmove", function (e) {
      if (startY === null) return;
      var drop = Math.max(0, Math.min(48, e.touches[0].clientY - startY));
      handle.style.transform = "translateY(" + drop + "px)";
    }, { passive: true });
    function release(e) {
      var far = startY !== null && e.type === "touchend" && e.changedTouches[0].clientY - startY > 40;
      startY = null;
      handle.style.transform = "";
      if (far) {
        e.preventDefault();
        askTendAll();
      }
    }
    handle.addEventListener("touchend", release);
    handle.addEventListener("touchcancel", release);
    return handle;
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
    var row = button("\ud83c\udf3f Tend row", "Queue Tend on the selected plot's row", function () { python("queue_tend_row"); });
    var stop = button("Stop queue", "Empty the Tend queue", function () { python("clear_tend_queue"); });
    stop.id = "tend-queue-stop";
    stop.hidden = true;
    tools.appendChild(row);
    tools.appendChild(stop);
    pull = pullHandle();
    viewport = document.createElement("div");
    viewport.id = "forest-viewport";
    viewport.className = "forest-viewport";
    grid.parentNode.insertBefore(tools, grid);
    grid.parentNode.insertBefore(pull, grid);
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
    closeAll();
    pull.remove();
    pull = null;
    viewport = null;
    tools = null;
    pair = null;
    grid.style.width = "";
    document.documentElement.classList.remove("canopy-phone-forest");
  }

  function apply() {
    if (PHONE.matches) mount(); else unmount();
  }

  new MutationObserver(function () { resize(); syncQueueButton(); paintSwipe(); }).observe(grid, { childList: true });
  window.addEventListener("resize", resize);
  PHONE.addEventListener("change", apply);
  apply();
})();
