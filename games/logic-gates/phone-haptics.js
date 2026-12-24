/* Logic Gates (R4-LGMO-4): a light vibration tick when a switch flips and a longer buzz when a level solves, only where
   the browser can vibrate. Off with the Vibration box in Settings (a per-device choice). Never the only signal. */
(function () {
  "use strict";
  var KEY = "logic-gates:haptics";
  var TICK = 12, BUZZ = [90, 50, 140];

  function $(id) { return document.getElementById(id); }
  function on() { try { return localStorage.getItem(KEY) !== "0"; } catch (e) { return true; } }
  function can() { return typeof navigator !== "undefined" && typeof navigator.vibrate === "function"; }
  function buzz(pattern) {
    if (!can() || !on()) return;
    try { navigator.vibrate(pattern); } catch (e) { /* a buzz is only a bonus */ }
  }
  function onView(e) {
    var d = e.detail, v = d.view, was = d.previous;
    if (!was || was.level.id !== v.level.id) return;
    if (v.table && v.table.ok && !(was.table && was.table.ok)) buzz(BUZZ);
    else if (d.request.action === "flip") buzz(TICK);
  }
  function init() {
    var box = $("haptics-checkbox");
    if (can()) {
      $("haptics-row").hidden = false;
      box.checked = on();
      box.addEventListener("change", function () {
        try { localStorage.setItem(KEY, box.checked ? "1" : "0"); } catch (e) { /* convenience only */ }
        buzz(TICK);
      });
    }
    document.addEventListener("lg:view", onView);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
