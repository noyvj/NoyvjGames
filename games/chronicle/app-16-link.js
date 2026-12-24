/* Chronicle, extra part 16: linking two moments on a phone by tapping one, then the other. A bar at the bottom keeps the
 * chosen cause in sight and offers Cancel; the answer shows there too, so there is no scrolling to find it. */
(function () {
  "use strict";

  var A = window.ChronicleApp;
  var $ = A.$, kit = A.kit, currentMode = A.currentMode, announce = A.announce, renderWeb = A.renderWeb;
  var last = "";

  function draw() {
    var bar = $("link-bar");
    var w = A.view && A.view.web && !A.view.web.locked ? A.view.web : null;
    var here = kit.isPhone() && currentMode() === "web" && w && w.status === "playing";
    var picked = here && A.webPick ? w.cards.filter(function (c) { return c.id === A.webPick; })[0] : null;
    var said = here && !picked ? w.message || "" : "";
    bar.hidden = !(picked || (said && said !== last));
    if (bar.hidden) return;
    $("link-bar-text").textContent = picked ? "Cause: " + picked.title + ". Now tap the moment it led to." : said;
    $("link-cancel-button").textContent = picked ? "Cancel" : "OK";
  }

  $("link-cancel-button").addEventListener("click", function () {
    var w = A.view && A.view.web;
    if (A.webPick) { A.webPick = null; announce("Put the card down."); }
    else last = (w && w.message) || "";
    renderWeb();
    A.afterRender();
  });
  A.hooks.push(draw);
})();
