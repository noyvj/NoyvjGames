/* Trade Empire's interactive star chart (R4-TEPC-1, R4-TEMO-1): zoom, pan and pointer gestures over #map-canvas.
   trade_mapview.py still draws the map; it calls begin() (size the canvas, set the zoom/pan transform), draws, then
   calls end() with where the colonies and ships are, and the decorators (route lines, rings) draw on top.
   What a click or a drag MEANS lives in orders-ui.js, which registers chart.on.<name> handlers. Nothing here sends a
   ship or spends anything. */
window.TradeChart = (function () {
  "use strict";

  var phone = window.matchMedia("(max-width: 640px)");
  var NODE_R = 22;
  var MARGIN = NODE_R + 24;
  var MIN_ZOOM = 1;
  var MAX_ZOOM = 4;
  var MAX_FIT = 2.4; // an early five-colony game must not blow the labels up to poster size
  var canvas = null;
  var view = { zoom: 1, cx: null, cy: null, scale: 1, w: 620, h: 450, box: [0, 0, 620, 450], layout: { nodes: {}, ships: {} } };
  var chart = { on: {}, decorators: [], view: view, force: false };

  function isPc() { return window.NOYVJ_LAYOUT === "pc"; }
  chart.isPc = isPc;
  chart.portrait = function () { return !isPc() && phone.matches; };

  function stars(ctx, w, h) {
    var seed = 7;
    ctx.fillStyle = "rgba(220, 226, 255, 0.35)";
    for (var i = 0; i < Math.round(w * h / 5200); i++) {
      seed = (seed * 16807) % 2147483647;
      var x = seed % Math.max(1, Math.round(w));
      seed = (seed * 16807) % 2147483647;
      ctx.fillRect(x, seed % Math.max(1, Math.round(h)), i % 7 === 0 ? 2 : 1, i % 7 === 0 ? 2 : 1);
    }
  }

  function clamp(value, low, high) { return Math.max(low, Math.min(high, value)); }

  var SAVER_MS = 4000, drawnAt = 0;
  chart.begin = function (target, ctx, dark, minX, minY, maxX, maxY) {
    canvas = target;
    var forced = chart.force;
    chart.force = false;
    // R4-TEMO-8: on battery saver the ships' positions are only repainted every few seconds, unless you touch the chart.
    if (document.documentElement.classList.contains("battery-saver") && !forced && Date.now() - drawnAt < SAVER_MS) return false;
    drawnAt = Date.now();
    var box = dark ? [0, 0, 620, 450] : [minX - MARGIN, minY - MARGIN, maxX + MARGIN, maxY + MARGIN];
    view.box = box;
    var bw = box[2] - box[0], bh = box[3] - box[1];
    var portrait = chart.portrait();
    canvas.style.aspectRatio = portrait ? String(clamp(bw / bh, 0.62, 1.2)) : "";
    var rect = canvas.getBoundingClientRect();
    var w = rect.width || 620, h = rect.height || 450;
    var dpr = window.devicePixelRatio || 1;
    if (canvas.width !== Math.round(w * dpr)) canvas.width = Math.round(w * dpr);
    if (canvas.height !== Math.round(h * dpr)) canvas.height = Math.round(h * dpr);
    view.w = w;
    view.h = h;
    if (dark) { view.zoom = 1; view.cx = view.cy = null; }
    view.scale = Math.min(w / bw, h / bh, MAX_FIT) * view.zoom;
    if (view.zoom <= MIN_ZOOM) { view.cx = view.cy = null; }
    var cx = view.cx === null ? (box[0] + box[2]) / 2 : clamp(view.cx, box[0], box[2]);
    var cy = view.cy === null ? (box[1] + box[3]) / 2 : clamp(view.cy, box[1], box[3]);
    view.midX = cx;
    view.midY = cy;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    stars(ctx, w, h);
    ctx.setTransform(view.scale * dpr, 0, 0, view.scale * dpr, (w / 2 - cx * view.scale) * dpr, (h / 2 - cy * view.scale) * dpr);
    canvas.style.touchAction = view.zoom > 1.01 ? "none" : "pan-y";
    return true;
  };

  chart.end = function (ctx, layoutJson) {
    view.layout = JSON.parse(layoutJson);
    ctx.save();
    chart.decorators.forEach(function (draw) { draw(ctx, view); });
    ctx.restore();
  };

  /* ---- coordinates and hit tests ---- */
  chart.toWorld = function (clientX, clientY) {
    var rect = canvas.getBoundingClientRect();
    return [(clientX - rect.left - view.w / 2) / view.scale + view.midX,
            (clientY - rect.top - view.h / 2) / view.scale + view.midY];
  };
  chart.toClient = function (point) {
    var rect = canvas.getBoundingClientRect();
    return [rect.left + (point[0] - view.midX) * view.scale + view.w / 2,
            rect.top + (point[1] - view.midY) * view.scale + view.h / 2];
  };
  function nearest(map, x, y, radius) {
    var best = null, distance = radius;
    Object.keys(map).forEach(function (id) {
      var d = Math.hypot(map[id][0] - x, map[id][1] - y);
      if (d <= distance) { best = id; distance = d; }
    });
    return best;
  }
  chart.hit = function (clientX, clientY) {
    if (!canvas) return { node: null, ship: null };
    var p = chart.toWorld(clientX, clientY);
    var ship = nearest(view.layout.ships, p[0], p[1], Math.max(8, 13 / view.scale));
    var node = nearest(view.layout.nodes, p[0], p[1], Math.max(NODE_R, 24 / view.scale));
    // A ship dot sits on a colony's rim: the colony still wins where the pointer is nearer its middle.
    if (ship && node) {
      var at = view.layout.nodes[node], on = view.layout.ships[ship];
      if (Math.hypot(at[0] - p[0], at[1] - p[1]) < Math.hypot(on[0] - p[0], on[1] - p[1])) ship = null;
    }
    return { node: node, ship: ship, x: p[0], y: p[1] };
  };
  /* The closest line among [{from, to}] under the pointer, or null. */
  chart.hitLane = function (clientX, clientY, lanes) {
    var p = chart.toWorld(clientX, clientY), best = null, distance = Math.max(9, 14 / view.scale);
    lanes.forEach(function (lane) {
      var a = view.layout.nodes[lane.from], b = view.layout.nodes[lane.to];
      if (!a || !b) return;
      var dx = b[0] - a[0], dy = b[1] - a[1], len = dx * dx + dy * dy || 1;
      var t = clamp(((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / len, 0, 1);
      var d = Math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy);
      if (d < distance) { best = lane; distance = d; }
    });
    return best;
  };

  /* ---- view changes ---- */
  var redrawQueued = false;
  chart.redraw = function () {
    if (redrawQueued) return;
    redrawQueued = true;
    window.requestAnimationFrame(function () {
      redrawQueued = false;
      chart.force = true;
      if (window.TradeUI) window.TradeUI.redraw();
    });
  };
  chart.zoomBy = function (factor, clientX, clientY) {
    if (!canvas) return;
    var rect = canvas.getBoundingClientRect();
    var x = clientX === undefined ? rect.left + view.w / 2 : clientX;
    var y = clientY === undefined ? rect.top + view.h / 2 : clientY;
    var before = chart.toWorld(x, y);
    var zoom = clamp(view.zoom * factor, MIN_ZOOM, MAX_ZOOM);
    var scale = view.scale / view.zoom * zoom;
    view.zoom = zoom;
    view.cx = before[0] - (x - rect.left - view.w / 2) / scale;
    view.cy = before[1] - (y - rect.top - view.h / 2) / scale;
    view.scale = scale; // a second pinch step can arrive before the redraw
    view.midX = view.cx;
    view.midY = view.cy;
    chart.redraw();
  };
  chart.panBy = function (dx, dy) {
    view.cx = view.midX - dx / view.scale;
    view.cy = view.midY - dy / view.scale;
    view.midX = view.cx;
    view.midY = view.cy;
    chart.redraw();
  };
  chart.centreOn = function (ids, zoom) {
    var points = ids.map(function (id) { return view.layout.nodes[id] || view.layout.ships[id]; }).filter(Boolean);
    if (!points.length) return;
    view.zoom = clamp(zoom || Math.max(view.zoom, 1.8), MIN_ZOOM, MAX_ZOOM);
    view.cx = points.reduce(function (s, p) { return s + p[0]; }, 0) / points.length;
    view.cy = points.reduce(function (s, p) { return s + p[1]; }, 0) / points.length;
    chart.redraw();
  };
  chart.reset = function () { view.zoom = 1; view.cx = view.cy = null; chart.redraw(); };

  function emit(name) {
    var handler = chart.on[name];
    if (handler) return handler.apply(null, Array.prototype.slice.call(arguments, 1));
    return undefined;
  }
  chart.emit = emit;

  var box = null;
  function drawBox(x1, y1, x2, y2) {
    if (x1 === undefined) { if (box) box.hidden = true; return; }
    if (!box) {
      box = document.createElement("div");
      box.id = "te-box";
      box.setAttribute("aria-hidden", "true");
      document.body.appendChild(box);
    }
    box.hidden = false;
    box.style.left = Math.min(x1, x2) + "px";
    box.style.top = Math.min(y1, y2) + "px";
    box.style.width = Math.abs(x2 - x1) + "px";
    box.style.height = Math.abs(y2 - y1) + "px";
  }
  function shipsInside(x1, y1, x2, y2) {
    return Object.keys(view.layout.ships).filter(function (id) {
      var at = chart.toClient(view.layout.ships[id]);
      return at[0] >= Math.min(x1, x2) && at[0] <= Math.max(x1, x2) && at[1] >= Math.min(y1, y2) && at[1] <= Math.max(y1, y2);
    });
  }

  /* ---- pointer and keyboard input ---- */
  var DOUBLE_TAP_MS = 350;
  function wire(target) {
    var drag = null;
    var fingers = {}, pinch = null, lastTap = null; // R4-TEMO-6
    function pair() {
      var at = Object.keys(fingers).map(function (id) { return fingers[id]; });
      if (at.length < 2) return null;
      return { gap: Math.hypot(at[0][0] - at[1][0], at[0][1] - at[1][1]), x: (at[0][0] + at[1][0]) / 2, y: (at[0][1] + at[1][1]) / 2 };
    }
    // Two fingers belong to the chart, never to the page.
    ["touchstart", "touchmove"].forEach(function (type) {
      target.addEventListener(type, function (e) { if (e.touches.length > 1 && e.cancelable) e.preventDefault(); }, { passive: false });
    });
    target.tabIndex = 0;
    target.classList.add("te-chart");
    target.setAttribute("aria-label", "Star chart of the trade network. Arrow keys pan, plus and minus zoom, 0 resets. " +
      "The colony buttons below the chart do everything a click does.");

    target.addEventListener("pointerdown", function (e) {
      if (e.button !== 0) return;
      canvas = target;
      if (e.pointerType === "touch") {
        if (e.isPrimary) { fingers = {}; pinch = null; }
        fingers[e.pointerId] = [e.clientX, e.clientY];
        if (Object.keys(fingers).length > 1) {
          pinch = pair();
          drag = null;
          chart.suppressTap = false;
          return;
        }
      }
      var hit = chart.hit(e.clientX, e.clientY);
      var touch = e.pointerType === "touch";
      drag = { id: e.pointerId, x: e.clientX, y: e.clientY, lastX: e.clientX, lastY: e.clientY, hit: hit, moved: false, mode: "tap", touch: touch };
      if (!touch && !hit.node && !hit.ship && (e.shiftKey || chart.selectMode)) drag.mode = "box"; // R4-TEPC-5
      else if (!touch && hit.node && !hit.ship && !e.shiftKey && !e.altKey) drag.mode = "route";
      else if (!hit.node && !hit.ship && (!touch || view.zoom > 1.01)) drag.mode = "pan";
      if (target.setPointerCapture) { try { target.setPointerCapture(e.pointerId); } catch (err) { /* synthetic event */ } }
    });
    target.addEventListener("pointermove", function (e) {
      canvas = target;
      if (fingers[e.pointerId]) fingers[e.pointerId] = [e.clientX, e.clientY];
      if (pinch) {
        var now = pair();
        if (now && now.gap > 10 && pinch.gap > 10) {
          chart.zoomBy(now.gap / pinch.gap, now.x, now.y);
          if (view.zoom > 1.01) chart.panBy(now.x - pinch.x, now.y - pinch.y);
          pinch = now;
        }
        return;
      }
      if (!drag || e.pointerId !== drag.id) {
        if (!drag && e.pointerType === "mouse") emit("hover", chart.hit(e.clientX, e.clientY), e);
        return;
      }
      if (!drag.moved && Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < 6) return;
      drag.moved = true;
      if (drag.mode === "box") {
        drawBox(drag.x, drag.y, e.clientX, e.clientY);
      } else if (drag.mode === "pan") {
        chart.panBy(e.clientX - drag.lastX, e.clientY - drag.lastY);
      } else if (drag.mode === "route") {
        var p = chart.toWorld(e.clientX, e.clientY);
        chart.draft = { from: drag.hit.node, to: p };
        emit("hover", { node: null }, e);
        chart.redraw();
      }
      drag.lastX = e.clientX;
      drag.lastY = e.clientY;
    });
    function finish(e, cancelled) {
      delete fingers[e.pointerId];
      if (pinch && Object.keys(fingers).length < 2) pinch = null;
      if (!drag || e.pointerId !== drag.id) return;
      var done = drag;
      drag = null;
      if (done.mode === "box" && done.moved) {
        drawBox();
        if (!cancelled) emit("box", shipsInside(done.x, done.y, e.clientX, e.clientY));
        return;
      }
      if (done.mode === "route" && done.moved) {
        chart.draft = null;
        var end = cancelled ? { node: null } : chart.hit(e.clientX, e.clientY);
        if (end.node && end.node !== done.hit.node) emit("route", done.hit.node, end.node);
        chart.redraw();
        return;
      }
      if (cancelled || done.moved) return;
      if (chart.suppressTap) { chart.suppressTap = false; return; } // a long-press already answered this touch
      if (done.hit.ship) emit("ship", done.hit.ship, e);
      else if (done.hit.node && done.touch && lastTap && lastTap.node === done.hit.node && e.timeStamp - lastTap.at < DOUBLE_TAP_MS) {
        lastTap = null;
        emit("doubleNode", done.hit.node, e);
      } else if (done.hit.node) {
        lastTap = { node: done.hit.node, at: e.timeStamp };
        emit("node", done.hit.node, e);
      }
      else emit("empty", e);
    }
    target.addEventListener("pointerup", function (e) { finish(e, false); });
    target.addEventListener("pointercancel", function (e) { finish(e, true); });
    target.addEventListener("pointerleave", function (e) { if (!drag) emit("hover", { node: null }, e); });
    target.addEventListener("wheel", function (e) {
      // In the Desktop layout the wheel zooms the chart; in the Classic page it must keep scrolling the page.
      if (!isPc() && !e.ctrlKey) return;
      e.preventDefault();
      canvas = target;
      chart.zoomBy(Math.exp(-e.deltaY * 0.0016), e.clientX, e.clientY);
    }, { passive: false });
    target.addEventListener("keydown", function (e) {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      var step = { ArrowLeft: [40, 0], ArrowRight: [-40, 0], ArrowUp: [0, 40], ArrowDown: [0, -40] }[e.key];
      if (step) { if (view.zoom > 1.01) { e.preventDefault(); chart.panBy(step[0], step[1]); } return; }
      if (e.key === "+" || e.key === "=") chart.zoomBy(1.25);
      else if (e.key === "-") chart.zoomBy(0.8);
      else if (e.key === "0") chart.reset();
    });
    if (window.ResizeObserver) {
      var last = "";
      new window.ResizeObserver(function () {
        var rect = target.getBoundingClientRect();
        var size = Math.round(rect.width) + "x" + Math.round(rect.height);
        if (size !== last) { last = size; chart.redraw(); }
      }).observe(target);
    }
    if (phone.addEventListener) phone.addEventListener("change", function () { chart.reset(); });
  }

  var found = document.getElementById("map-canvas");
  if (found) { canvas = found; wire(found); }
  return chart;
})();
