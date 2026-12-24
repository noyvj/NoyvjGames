/* Trade Empire on a phone (the Classic page, up to 640px wide): the tools a thumb uses. Everything it adds is
   hidden on wider screens by phone.css, and the Desktop page is left alone. */
(function () {
  "use strict";
  var ui = window.TradeUI, chart = window.TradeChart;
  if (window.NOYVJ_LAYOUT === "pc" || !ui || !chart) return;
  var phone = window.matchMedia("(max-width: 640px)");

  /* ---- R4-TEMO-2: a strip of ships inside the docked panel at the bottom of the screen ---- */
  var dock = document.getElementById("mobile-needs-strip");
  if (!dock) return;
  var strip = ui.el("div", "te-ship-strip", "te-phone-only");
  strip.setAttribute("role", "group");
  strip.setAttribute("aria-label", "Ships: tap one for its orders");
  dock.insertBefore(strip, dock.firstChild);
  var stripHtml = "";
  ui.onSnapshot(function (snap) {
    var html = snap.ships.map(function (s) {
      var mark = ui.priority(s.id) === "high" ? " ▲" : "";
      var state = s.expedition ? "away" : s.automated ? "auto" : !s.location ? "flying" : s.loaded ? "loaded" : "idle";
      return "<span class='te-strip-item' data-ship-menu='" + s.id + "'>" + ui.button(s.name + mark + " · " + state, "openShip", { ship: s.id },
        ' aria-label="Orders for ' + ui.esc(s.name) + ", " + ui.esc(ui.shipState(s)) + '"') + "</span>";
    }).join("");
    if (html === stripHtml) return;
    var key = strip.contains(document.activeElement) && document.activeElement.getAttribute("data-key");
    var left = strip.scrollLeft;
    stripHtml = html;
    strip.innerHTML = html;
    strip.scrollLeft = left;
    if (key) {
      var again = Array.prototype.filter.call(strip.querySelectorAll("[data-key]"), function (n) { return n.getAttribute("data-key") === key; })[0];
      if (again) again.focus({ preventScroll: true });
    }
  });
  ui.actions.openShip = function (data) { ui.openShip(data.ship); };
  chart.on.ship = function (id) { if (phone.matches) ui.openShip(id); };
})();
