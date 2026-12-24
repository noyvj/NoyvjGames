/* Dead Reckoning, R4-DEPC-8 (Desktop page): the tide table as a window docked beside the chart. Every tidal stream on the chart has its
   timetable there (the same words as "The chart in words"), and the row in force during the hours of the selected leg is marked with words
   and a bold border. It reads view.sea only: what the chart itself prints. Loaded after app.js. */
(function () {
  "use strict";
  var app = window.DeadReckoningApp;
  if (window.NOYVJ_LAYOUT !== "pc") return;
  var KEY = "dead-reckoning:tide-dock";
  var $ = function (id) { return document.getElementById(id); };
  var panel = $("chart-panel"), dock = $("tide-dock"), button = $("tide-dock-button");
  var open = false;
  try { open = localStorage.getItem(KEY) === "1"; } catch (e) { /* closed */ }

  function el(tag, text, cls) {
    var n = document.createElement(tag);
    if (text !== undefined) n.textContent = text;
    if (cls) n.className = cls;
    return n;
  }
  function fmt(n) { return String(Math.round(n * 100) / 100); }

  function render(view) {
    button.setAttribute("aria-expanded", String(open));
    dock.hidden = !open;
    panel.classList.toggle("tide-open", open);
    if (!open) return;
    var body = $("tide-dock-body");
    body.textContent = "";
    var tidal = view.sea.zones.filter(function (z) { return z.rows; });
    if (!tidal.length) {
      body.appendChild(el("p", "No tidal stream on this chart: its water does not change with the clock.", "note"));
      return;
    }
    var i = Math.min(app.selected(), Math.max(0, view.legs.length - 1));
    var from = view.sea.start_hour;
    for (var k = 0; k < i; k++) from += view.legs[k].hours;
    var to = from + (view.legs[i] ? view.legs[i].hours : 0);
    var mine = view.legs.length ? "leg " + (i + 1) + " (hours " + fmt(from) + " to " + fmt(to) + ")" : "the start (hour " + fmt(from) + ")";
    tidal.forEach(function (zone) {
      var table = el("table");
      table.appendChild(el("caption", zone.name));
      var rows = el("tbody");
      var current = -1;
      zone.rows.forEach(function (r, n) { if (r[0] <= from + 1e-9) current = n; });
      zone.rows.forEach(function (r, n) {
        var during = view.legs.length && r[0] > from + 1e-9 && r[0] < to - 1e-9;
        var tr = el("tr", undefined, n === current ? "now" : during ? "during" : "");
        tr.appendChild(el("th", "Hour " + fmt(r[0])));
        var td = el("td", r[1]);
        if (n === current) td.appendChild(el("b", " ◀ in force at " + mine));
        else if (during) td.appendChild(el("b", " ◀ changes during leg " + (i + 1)));
        tr.appendChild(td);
        rows.appendChild(tr);
      });
      table.appendChild(rows);
      body.appendChild(table);
    });
  }

  function set(value) {
    open = value;
    try { localStorage.setItem(KEY, open ? "1" : "0"); } catch (e) { /* a display choice only */ }
    render(app.view());
    if (window.DeadReckoningView) window.DeadReckoningView.apply();
  }
  button.hidden = false;
  button.addEventListener("click", function () { set(!open); });
  $("tide-dock-close").addEventListener("click", function () { set(false); button.focus(); });
  app.onRender(render);
})();
