/* Undersleep, phone layout: an opt-in dim night colour matched to the character's rhythm, so planning at bedtime is easy on the
   eyes. "Around my character's bedtime" looks at this device's clock (only for the colour: no rule reads it) from two hours before
   the character's planned sleep until their waking time, and the warmth follows their chronotype. No timers. Glue only. */
(function () {
  "use strict";

  var A = window.UndersleepApp;
  var $ = A.$;
  var KEY = "undersleep-evening-dim";
  var select = $("dim-select"), veil = $("dim-veil");
  document.body.appendChild(veil);

  var stored = A.lsGet(KEY);
  select.value = stored === "rhythm" || stored === "on" ? stored : "off";

  // The engine's sleep block, if one is planned; otherwise eight hours before waking.
  function bedtime() {
    var sleeps = A.view.blocks.filter(function (b) { return b.kind === "sleep"; });
    sleeps.sort(function (a, b) { return b.length - a.length; });
    return sleeps.length ? sleeps[0].start : (A.view.wake + 960) % 1440;
  }
  A.isEvening = function (minute, bed, wake) {
    var from = (bed + 1320) % 1440;                      // two hours before bed
    return ((minute - from + 1440) % 1440) < ((wake - from + 1440) % 1440);
  };
  function apply() {
    var on = false;
    if (A.view && A.isPhone() && select.value !== "off") {
      var now = new Date();
      on = select.value === "on" || A.isEvening(now.getHours() * 60 + now.getMinutes(), bedtime(), A.view.wake);
    }
    if (on) document.documentElement.setAttribute("data-dim", A.view.chronotype);
    else document.documentElement.removeAttribute("data-dim");
  }
  select.addEventListener("change", function () { A.lsSet(KEY, select.value); apply(); });
  $("display-reset-button").addEventListener("click", function () { select.value = "off"; A.lsSet(KEY, "off"); apply(); });
  document.addEventListener("visibilitychange", apply);
  A.renderers.push(apply);
})();
