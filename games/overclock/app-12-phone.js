/* Overclock, part 12: what is different on a phone (the Classic page no wider than 600px). The same ring and rules; only how you touch them changes. Glue only. */
(function () {
  "use strict";

  var A = window.OverclockApp;
  var $ = A.$, el = A.el, setText = A.setText;
  if (window.NOYVJ_LAYOUT === "pc") return;
  var narrow = window.matchMedia("(max-width: 600px)");

  A.isPhone = function () { return narrow.matches; };
  // Tap a slot and then its neighbour, or drag one onto the other.
  A.dragAllowed = A.isPhone;

  function redraw() { if (A.view) A.render(); }
  if (narrow.addEventListener) narrow.addEventListener("change", redraw);
  else if (narrow.addListener) narrow.addListener(redraw);

  A.renderers.push(function () {
    $("game").setAttribute("data-phone", String(A.isPhone()));
    if (!A.isPhone() || A.view.phase === "cleared") return;
    setText($("ring-help"), A.editing() ? "Slot 1 fires first. Tap two slots, or drag one onto another, to swap them."
      : "Tap a slot then its neighbour, or drag between them. " + A.view.run.swaps_left + " of " + A.view.run.swaps_max + " swaps left.");
  });
})();
