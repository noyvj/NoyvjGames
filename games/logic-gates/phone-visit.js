/* Logic Gates on a phone (R4-LGMO-5): reopen on the level exactly as it was left. The wires are already in the save the page
   keeps after every change; this adds what the save does not hold: the switch positions (or script step), the zoom and
   where the board was scrolled to. A per-device note, never part of a save code. */
(function () {
  "use strict";
  var KEY = "logic-gates:visit";
  var BOOT = { open: 1, difficulty: 1, place: 1, resume: 1 };     // redraws the player did not ask for
  var touched = false, busy = false;

  function $(id) { return document.getElementById(id); }
  function page() { return window.LogicGatesPage; }
  function view() { return page() ? page().view() : null; }
  function phone() {
    if (window.NOYVJ_LAYOUT === "pc") return false;
    try { return window.innerWidth <= 600 || window.matchMedia("(pointer: coarse)").matches; } catch (e) { return window.innerWidth <= 600; }
  }
  function read() {
    try {
      var d = JSON.parse(localStorage.getItem(KEY) || "null");
      return d && typeof d === "object" ? d : null;
    } catch (e) { return null; }
  }
  function write() {
    var v = view(), sc = $("board-scroll");
    if (!touched || !v || !phone()) return;
    var data = { level: v.level.id, inputs: v.probe.inputs, step: v.probe.step, zoom: window.LogicGatesZoom.get(), x: Math.round(sc.scrollLeft), y: Math.round(sc.scrollTop) };
    try { localStorage.setItem(KEY, JSON.stringify(data)); } catch (e) { /* convenience only */ }
  }
  function differs(v, d) {
    if (typeof d.step === "number") return v.probe.step !== d.step;
    return v.level.ins.some(function (n) { return (d.inputs && d.inputs[n] === 1 ? 1 : 0) !== v.probe.inputs[n]; });
  }
  // Until the player does something, every fresh draw (the first one, or a save loading) goes back to the visit.
  function restore() {
    var v = view(), d = read();
    if (busy || touched || !phone() || !d || !v || d.level !== v.level.id) return;
    busy = true;
    if (differs(v, d)) page().send({ action: "resume", inputs: d.inputs, step: d.step });
    if (typeof d.zoom === "number" && isFinite(d.zoom)) window.LogicGatesZoom.set(d.zoom);
    $("board-scroll").scrollLeft = +d.x || 0;
    $("board-scroll").scrollTop = +d.y || 0;
    busy = false;
  }
  function onView(e) {
    if (BOOT[e.detail.request.action]) restore();
    else { touched = true; write(); }
  }
  function init() {
    document.addEventListener("lg:view", onView);
    ["board-scroll", "zoom-in-button", "zoom-out-button", "lg-fit-btn"].forEach(function (id) {
      $(id).addEventListener("pointerdown", function () { touched = true; });
      $(id).addEventListener("click", write);
    });
    $("board-scroll").addEventListener("scroll", write);
    $("board-scroll").addEventListener("touchend", write);
    window.addEventListener("pagehide", write);
    document.addEventListener("visibilitychange", function () { if (document.visibilityState === "hidden") write(); });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
