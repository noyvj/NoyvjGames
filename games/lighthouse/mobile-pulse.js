/*
 * Lighthouse -- R4-LHMO-3: a soft pulse in the phone once each time the beam finishes a sweep (Settings > On a phone, off
 * until chosen). The beat is the beam's own animation, so it needs no timer: a paused night, a stopped clockwork, a lamp
 * that is out, reduced motion or effects off all hold the beam still and therefore send nothing. Where the browser cannot
 * vibrate (iPhones, desktops) the box is switched off and says so. It reads the page only; the engine never hears of it.
 */
(function () {
  "use strict";
  var beam = document.getElementById("beam");
  var box = document.getElementById("phone-pulse-checkbox");
  if (!beam || !box) return;

  var able = typeof navigator.vibrate === "function";
  if (!able) {
    box.disabled = true;
    var note = document.getElementById("phone-pulse-note");
    if (note) note.hidden = false;
  }

  var phone = window.matchMedia ? window.matchMedia("(max-width: 600px)") : null;

  beam.addEventListener("animationiteration", function () {
    var prefs = window.LighthousePhonePrefs;
    if (!able || !prefs || prefs.get("pulse") !== "on") return;
    if (document.hidden || document.documentElement.getAttribute("data-layout") === "pc") return;
    if (phone && !phone.matches) return;
    try { navigator.vibrate(30); } catch (e) { /* a refusal is silent: the light says everything the pulse does */ }
  });
})();
