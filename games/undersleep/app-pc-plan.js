/* Undersleep, Desktop layout only: the flat 24-hour strip under the ring. Does nothing on the Classic page. Glue only. */
(function () {
  "use strict";

  if (window.NOYVJ_LAYOUT !== "pc") return;
  var A = window.UndersleepApp;
  var $ = A.$;

  var strip = $("strip-holder");
  strip.hidden = false;

  // ---- the strip: the same blocks as the ring, so dragging on either one moves it on both ---------------------------------------
  function stripAt(event) {
    var box = strip.querySelector("svg").getBoundingClientRect();
    var part = Math.max(0, Math.min(0.999, (event.clientX - box.left) / box.width));
    return { minutes: Math.floor(part * 96) * 15, high: (event.clientY - box.top) / box.height };
  }
  A.dragSurface(strip, stripAt, function (at) {
    if (at.high < 0.85) A.send({ action: "add", kind: A.chosenKind(), start: at.minutes });
  });
  A.renderers.push(function () { A.svg(strip, A.view.strip); });
})();
