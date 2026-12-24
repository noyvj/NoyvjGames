/* Last Line, phone layout: a fast-forward chip under the thumb while a wave walks: each tap steps 1x, 2x, 4x. It is remembered. */
(function () {
  "use strict";

  var A = window.LastLineApp;
  if (A.isPc) return;
  var $ = A.$, setText = A.setText;
  var chip = $("ff-chip"), NEXT = { 1: 2, 2: 4, 4: 1 };

  function label(speed) {
    setText(chip, "⏩ " + speed + "x");
    chip.setAttribute("aria-label", "Wave speed " + speed + " times. Tap for " + NEXT[speed] + " times.");
  }
  A.speedChanged = label;
  function show() { chip.hidden = !A.replay || !A.isPhone(); }
  chip.addEventListener("click", function () {
    var next = NEXT[A.speed()];
    window.LastLineSettings.setSpeed(next);
    A.setSpeed(next);
  });
  // A replay starts with a render and ends with one, so this is all it needs.
  A.renderers.push(function () { label(A.speed()); show(); });
})();
