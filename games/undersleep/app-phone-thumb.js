/* Undersleep, phone layout: a small picture of the room in the header; a tap goes to the home view. Glue only. */
(function () {
  "use strict";

  var A = window.UndersleepApp;
  var $ = A.$;
  A.renderers.push(function () { if (A.isPhone()) A.svg($("room-thumb-art"), A.view.room); });
  $("room-thumb").addEventListener("click", function () {
    var home = $("home-panel");
    home.tabIndex = -1;
    home.focus({ preventScroll: true });
    var still = document.documentElement.getAttribute("data-reduced-motion") === "true";
    home.scrollIntoView({ block: "start", behavior: still ? "auto" : "smooth" });
  });
})();
