/* Dead Reckoning -- tools that work on the chart itself. Loaded after chart-view.js.
   Desktop page: a readout of the spot under the cursor, or of the ruler's marked point P for the keyboard (R4-DEPC-3): position in nautical
   miles, the stream there as an arrow and words, and the tide at the clock hour of the selected leg. It reads only what the chart prints
   (view.sea), never the truth.
   Fix marks are the player's own pencil crosses, kept on this device per chart and never part of a save. A right click (or the Chart tools
   button, or Shift+F10 on the focused chart) opens a small menu: drop a fix mark, measure from the ship, add a waypoint (R4-DEPC-4). */
(function () {
  "use strict";
  var app = window.DeadReckoningApp;
  var PC = window.NOYVJ_LAYOUT === "pc";
  var $ = function (id) { return document.getElementById(id); };
  var holder = $("chart-holder");
  var ARROWS = ["↑", "↗", "→", "↘", "↓", "↙", "←", "↖"];
  var hover = null;          // the chart position under the cursor

  function fmt(n) { return String(Math.round(n * 10) / 10); }
  function deg(h) { return String(Math.round((h % 360 + 360) % 360) % 360).padStart(3, "0"); }
  function range(pair, k) {
    var lo = Math.abs(pair[0] * k), hi = Math.abs(pair[1] * k);
    return Math.abs(hi - lo) < 0.05 ? fmt(lo) + " kn" : fmt(lo) + " to " + fmt(hi) + " kn";
  }
  function arrow(set) { return ARROWS[Math.round(((set % 360) + 360) % 360 / 45) % 8]; }

  // The clock hour and leg number the player is working on: the start of the selected leg, or of the passage when there is no leg yet.
  function legClock(view) {
    var i = Math.min(app.selected(), Math.max(0, view.legs.length - 1));
    var t0 = view.sea.start_hour;
    for (var k = 0; k < i; k++) t0 += view.legs[k].hours;
    return { i: i, from: t0, to: t0 + (view.legs[i] ? view.legs[i].hours : 0), any: view.legs.length > 0 };
  }

  function streamText(zone, hour) {
    if (!zone.tide) {
      return zone.name + ": " + arrow(zone.set) + " sets toward " + deg(zone.set) + " at " + range(zone.drift, 1) + ".";
    }
    var k = Math.cos(2 * Math.PI * (hour - zone.tide.phase) / zone.tide.period);
    if (Math.abs(k) < 0.15) return zone.name + " (tidal): slack water at hour " + fmt(hour) + ".";
    var set = k > 0 ? zone.set : zone.set + 180;
    return zone.name + " (tidal): " + arrow(set) + " at hour " + fmt(hour) + " it runs toward " + deg(set) + " at " + range(zone.drift, Math.abs(k)) + ".";
  }

  function describe(view, pt, label) {
    var when = legClock(view);
    var zones = view.sea.zones.filter(function (z) {
      return pt.x >= z.rect[0] && pt.x <= z.rect[2] && pt.y >= z.rect[1] && pt.y <= z.rect[3];
    });
    var tidal = zones.some(function (z) { return z.tide; });
    var text = label + " " + fmt(pt.x) + " east, " + fmt(pt.y) + " north. ";
    text += zones.length ? zones.map(function (z) { return streamText(z, when.from); }).join(" ") : "No charted stream here.";
    if (tidal && when.any) text += " (Hour " + fmt(when.from) + " is when leg " + (when.i + 1) + " starts.)";
    return text;
  }

  function show() {
    var box = $("hover-readout");
    var view = app.view();
    box.hidden = !PC || !view;
    if (box.hidden) return;
    var text;
    if (hover) text = describe(view, hover, "Cursor:");
    else if (view.phase === "plan" && view.point) text = describe(view, view.point, "Point P:");
    else text = "Move over the chart (or mark a point P in the ruler) to read the position, stream and tide there.";
    if (box.textContent !== text) box.textContent = text;
  }

  // ---- fix marks ------------------------------------------------------------------------------------
  var MARKS_KEY = "dead-reckoning:marks", MARKS_MAX = 20, CHARTS_MAX = 12;
  function allMarks() {
    try {
      var all = JSON.parse(localStorage.getItem(MARKS_KEY));
      return Array.isArray(all) ? all.filter(function (e) { return e && typeof e.chart === "string" && Array.isArray(e.marks); }) : [];
    } catch (e) { return []; }
  }
  function marksOf(chartId) {
    var found = allMarks().filter(function (e) { return e.chart === chartId; })[0];
    return (found ? found.marks : []).filter(function (m) { return Array.isArray(m) && isFinite(m[0]) && isFinite(m[1]); }).slice(0, MARKS_MAX);
  }
  function saveMarks(chartId, marks) {
    var all = allMarks().filter(function (e) { return e.chart !== chartId; });
    if (marks.length) all.unshift({ chart: chartId, marks: marks });
    try { localStorage.setItem(MARKS_KEY, JSON.stringify(all.slice(0, CHARTS_MAX))); } catch (e) { /* pencil marks are a convenience */ }
  }
  function drawMarks(view) {
    var svg = holder.querySelector("svg.dr-chart");
    if (!svg) return;
    var old = svg.querySelector(".dr-pencil");
    if (old) old.remove();
    var marks = marksOf(view.chart.id);
    var clear = $("clear-marks-button");
    if (clear) clear.hidden = !marks.length;
    if (!marks.length) return;
    var NS = "http://www.w3.org/2000/svg", f = view.frame;
    var g = document.createElementNS(NS, "g");
    g.setAttribute("class", "dr-pencil");
    marks.forEach(function (m, i) {
      var x = f.left + m[0] * f.s, y = f.top + (f.size - m[1]) * f.s;
      var cross = document.createElementNS(NS, "path");
      cross.setAttribute("class", "dr-pencil-cross");
      cross.setAttribute("d", "M" + (x - 6) + "," + (y - 6) + " L" + (x + 6) + "," + (y + 6) + " M" + (x - 6) + "," + (y + 6) + " L" + (x + 6) + "," + (y - 6));
      var label = document.createElementNS(NS, "text");
      label.setAttribute("class", "dr-label dr-pencil-label");
      label.setAttribute("x", x + 9);
      label.setAttribute("y", y - 6);
      label.textContent = "M" + (i + 1);
      g.appendChild(cross);
      g.appendChild(label);
    });
    svg.appendChild(g);
  }
  function addMark(pt) {
    var view = app.view();
    if (!view || !pt) return;
    var marks = marksOf(view.chart.id);
    marks.push([Math.round(pt.x * 10) / 10, Math.round(pt.y * 10) / 10]);
    if (marks.length > MARKS_MAX) marks.shift();
    saveMarks(view.chart.id, marks);
    drawMarks(view);
    app.toast("Fix mark M" + marks.length + " at " + fmt(pt.x) + " east, " + fmt(pt.y) + " north.");
  }
  function clearMarks() {
    var view = app.view();
    saveMarks(view.chart.id, []);
    drawMarks(view);
    app.toast("Fix marks cleared.");
  }

  // ---- what the menu does ---------------------------------------------------------------------------
  function markPoint(pt) {
    app.send({ action: "point", x: pt.x, y: pt.y });
    $("ruler").open = true;
  }
  function measureFromShip(pt) {
    markPoint(pt);
    var p = app.view().point;
    if (p) $("measure-readout").textContent = "From the ship (the end of your plot): " + fmt(p.distance) + " nm on " + deg(p.bearing) + ".";
  }
  function addWaypoint(pt) {
    markPoint(pt);
    app.select(app.view().legs.length);
    app.send({ action: "helper", kind: "naive", target: "point" });
  }

  // The middle of what is on screen: where a keyboard-opened menu works when no point is marked.
  function middle() {
    var box = holder.getBoundingClientRect();
    return app.chartXY(box.left + box.width / 2, box.top + box.height / 2);
  }

  var menu = null, menuFrom = null;
  function closeMenu(refocus) {
    if (!menu) return;
    menu.remove();
    menu = null;
    if (refocus && menuFrom && document.contains(menuFrom)) menuFrom.focus({ preventScroll: true });
  }
  function openMenu(pt, clientX, clientY, from) {
    closeMenu(false);
    var view = app.view();
    if (!view || view.phase !== "plan" || !pt) return;
    menuFrom = from || null;
    menu = document.createElement("div");
    menu.id = "chart-menu";
    menu.className = "chart-menu";
    menu.setAttribute("role", "menu");
    menu.setAttribute("aria-label", "Chart tools at " + fmt(pt.x) + " east, " + fmt(pt.y) + " north");
    var head = document.createElement("p");
    head.textContent = "At " + fmt(pt.x) + " east, " + fmt(pt.y) + " north";
    menu.appendChild(head);
    var hard = window.NoyvjDifficulty && window.NoyvjDifficulty.get("dead-reckoning") === "hard";
    var items = [["Drop a fix mark", function () { addMark(pt); }], ["Measure from the ship", function () { measureFromShip(pt); }],
      ["Add a waypoint (a leg steered straight to it)" + (hard ? ": off on Hard" : ""), function () { addWaypoint(pt); }, hard]];
    if (marksOf(view.chart.id).length) items.push(["Clear my fix marks", clearMarks]);
    items.forEach(function (item) {
      var b = document.createElement("button");
      b.type = "button";
      b.setAttribute("role", "menuitem");
      b.textContent = item[0];
      if (item[2]) b.setAttribute("aria-disabled", "true");
      b.addEventListener("click", function () {
        if (item[2]) return;
        closeMenu(true);
        item[1]();
      });
      menu.appendChild(b);
    });
    menu.addEventListener("keydown", function (e) {
      var all = Array.prototype.slice.call(menu.querySelectorAll("button"));
      var i = all.indexOf(document.activeElement);
      if (e.key === "Tab") closeMenu(true);
      else if (e.key === "ArrowDown") all[(i + 1) % all.length].focus();
      else if (e.key === "ArrowUp") all[(i + all.length - 1) % all.length].focus();
      else { if (e.key !== "Enter" && e.key !== " ") e.stopPropagation(); return; }
      e.preventDefault();
      e.stopPropagation();
    });
    document.body.appendChild(menu);
    menu.style.left = Math.max(4, Math.min(clientX, window.innerWidth - menu.offsetWidth - 4)) + "px";
    menu.style.top = Math.max(4, Math.min(clientY, window.innerHeight - menu.offsetHeight - 4)) + "px";
    menu.querySelector("button").focus({ preventScroll: true });
  }
  function openMenuAtFocus(from) {
    var view = app.view();
    var box = holder.getBoundingClientRect();
    var pt = view && view.point ? { x: view.point.x, y: view.point.y } : middle();
    openMenu(pt, box.left + box.width / 2, box.top + box.height / 3, from);
  }

  if (PC) {
    holder.addEventListener("contextmenu", function (e) {
      var pt = app.chartXY(e.clientX, e.clientY);
      if (!pt || app.view().phase !== "plan") return;
      e.preventDefault();
      openMenu(pt, e.clientX, e.clientY, holder);
    });
    holder.addEventListener("keydown", function (e) {
      if (e.key === "ContextMenu" || (e.key === "F10" && e.shiftKey)) {
        e.preventDefault();
        openMenuAtFocus(holder);
      }
    });
    // Escape closes the menu only. The Desktop shell also listens for Escape (it opens its own Menu), so mark the key as used first.
    document.addEventListener("keydown", function (e) {
      if (e.key !== "Escape" || !menu) return;
      e.__pcMenuOpened = true;
      e.preventDefault();
      e.stopPropagation();
      closeMenu(true);
    }, true);
    var toolsButton = $("chart-menu-button");
    toolsButton.hidden = false;
    toolsButton.addEventListener("click", function () { openMenuAtFocus(toolsButton); });
    $("clear-marks-button").addEventListener("click", clearMarks);
    document.addEventListener("pointerdown", function (e) { if (menu && !menu.contains(e.target)) closeMenu(false); });
  }

  if (PC) {
    holder.addEventListener("mousemove", function (e) {
      hover = app.chartXY(e.clientX, e.clientY);
      show();
    });
    holder.addEventListener("mouseleave", function () { hover = null; show(); });
  }
  // ---- layers (R4-DEPC-6): what the chart draws. Hiding changes only the picture; "The chart in words" always lists everything. ----
  var LAYERS_KEY = "dead-reckoning:layers-off";
  var LAYERS = ["currents", "wind", "hazards", "grid", "labels"];
  function layersOff() {
    try {
      var list = JSON.parse(localStorage.getItem(LAYERS_KEY));
      return Array.isArray(list) ? LAYERS.filter(function (l) { return list.indexOf(l) !== -1; }) : [];
    } catch (e) { return []; }
  }
  function applyLayers(off) {
    LAYERS.forEach(function (l) { holder.classList.toggle("no-" + l, off.indexOf(l) !== -1); });
    $("layers-note").textContent = off.indexOf("hazards") !== -1 ? "Hazards are hidden from the picture only: they are still there." : "";
  }
  if (PC) {
    $("layers-box").hidden = false;
    var off = layersOff();
    Array.prototype.forEach.call($("layers-box").querySelectorAll("input[data-layer]"), function (box) {
      box.checked = off.indexOf(box.dataset.layer) === -1;
      box.addEventListener("change", function () {
        off = layersOff().filter(function (l) { return l !== box.dataset.layer; });
        if (!box.checked) off.push(box.dataset.layer);
        try { localStorage.setItem(LAYERS_KEY, JSON.stringify(off)); } catch (e) { /* a display choice only */ }
        applyLayers(off);
      });
    });
    applyLayers(off);
  }

  // ---- phones: a long press drops a fix mark (R4-DEMO-3). The button does the same with a tap, then a tap on the chart. ----------------
  var HOLD_MS = 550, SLOP = 9;
  var held = null;            // the press being timed
  var fired = false;          // the press became a mark, so the click that follows is not a ruler tap
  var placing = false;        // the Fix mark button is armed: the next tap on the chart drops the mark
  function isPhone() { return !PC && window.DeadReckoningView && window.DeadReckoningView.isPhone(); }
  function buzz() {
    var quiet = document.documentElement.getAttribute("data-effects") === "off" || document.documentElement.getAttribute("data-reduced-motion") === "true";
    if (navigator.vibrate && !quiet) { try { navigator.vibrate(25); } catch (e) { /* only a bonus */ } }
  }
  function cancelHold() {
    if (held) clearTimeout(held.timer);
    held = null;
  }
  function arm(on) {
    placing = on;
    var b = $("fix-mark-button");
    b.setAttribute("aria-pressed", String(on));
    b.textContent = on ? "Tap the chart…" : "Fix mark";
  }
  holder.addEventListener("pointerdown", function (e) {
    cancelHold();
    fired = false;
    if (!isPhone() || e.pointerType === "mouse" || !e.isPrimary || app.view().phase !== "plan") return;
    var x = e.clientX, y = e.clientY;
    held = { x: x, y: y, timer: setTimeout(function () {
      held = null;
      var pt = app.chartXY(x, y);
      if (!pt) return;
      fired = true;
      buzz();
      addMark(pt);
    }, HOLD_MS) };
  });
  document.addEventListener("pointermove", function (e) {
    if (held && Math.hypot(e.clientX - held.x, e.clientY - held.y) > SLOP) cancelHold();
  });
  document.addEventListener("pointerdown", function (e) { if (!e.isPrimary) cancelHold(); });      // a second finger: it is a pinch
  document.addEventListener("pointerup", cancelHold);
  document.addEventListener("pointercancel", cancelHold);
  holder.addEventListener("contextmenu", function (e) { if (isPhone()) e.preventDefault(); });      // Android's own long-press menu
  holder.addEventListener("click", function (e) {
    var pt = placing ? app.chartXY(e.clientX, e.clientY) : null;
    if (fired || pt) {
      e.stopImmediatePropagation();
      if (pt && !fired) { addMark(pt); arm(false); }
      fired = false;
    }
  }, true);
  $("fix-mark-button").addEventListener("click", function (e) {
    var view = app.view();
    // from the keyboard there is no tap to wait for: the mark goes on the point P (or the middle of what is shown)
    if (e.detail === 0) addMark(view.point ? { x: view.point.x, y: view.point.y } : middle());
    else arm(!placing);
  });
  if (!PC) $("clear-marks-button").addEventListener("click", clearMarks);

  app.onRender(function (view) {
    closeMenu(false);
    $("fix-mark-button").hidden = !isPhone() || view.phase !== "plan";
    drawMarks(view);
    show();
  });
  window.DeadReckoningTools = { addMark: addMark, clearMarks: clearMarks, marks: marksOf, middle: middle };
})();
