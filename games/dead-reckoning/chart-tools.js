/* Dead Reckoning -- tools that work on the chart itself. Loaded after chart-view.js.
   Desktop page: a readout of the spot under the cursor, or of the ruler's marked point P for the keyboard (R4-DEPC-3): position in nautical
   miles, the stream there as an arrow and words, and the tide at the clock hour of the selected leg. It reads only what the chart prints
   (view.sea), never the truth. */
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

  if (PC) {
    holder.addEventListener("mousemove", function (e) {
      hover = app.chartXY(e.clientX, e.clientY);
      show();
    });
    holder.addEventListener("mouseleave", function () { hover = null; show(); });
  }
  app.onRender(show);
})();
