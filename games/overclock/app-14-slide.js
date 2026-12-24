/* Overclock, part 14: a phone's Overclock is a slide, so a stray tap cannot arm it. Slide the knob to the end. Without sliding: tap the knob, then press
   "Confirm overclock"; from the keyboard: arrows or End on the knob (or O). Turning it off is one tap. Firing still takes its own press. Glue only. */
(function () {
  "use strict";

  var A = window.OverclockApp;
  var $ = A.$, setText = A.setText;
  if (window.NOYVJ_LAYOUT === "pc") return;
  var knob = $("slide-knob"), track = $("slide-track");
  var confirming = false, value = 0, grab = null, dragged = false;

  function can() { return A.view && A.view.phase === "fight" && A.view.run.can_overclock; }

  function place(percent) {
    value = Math.max(0, Math.min(100, Math.round(percent)));
    knob.style.left = "calc(" + value + "% - " + (value / 100) + " * var(--knob))";
    knob.setAttribute("aria-valuenow", String(value));
  }

  function arm() {
    confirming = false;
    place(0);
    if (can() && !A.ui.overclock) A.toggleOverclock();
    else render();
    if (A.ui.overclock) $("slide-off").focus({ preventScroll: true });
  }

  function render() {
    var v = A.view;
    var show = v.phase === "fight" && A.isPhone() && $("lockin-bar").hidden;
    $("oc-slide").hidden = !show;
    if (v.phase !== "fight" || !A.isPhone()) { confirming = false; return; }
    $("dock-row").hidden = false;
    if (!can()) confirming = false;
    var on = A.ui.overclock && can();
    $("slide-armed").hidden = !on;
    $("slide-confirm").hidden = on || !confirming;
    track.hidden = on || confirming;
    knob.setAttribute("aria-disabled", String(!can()));
    knob.setAttribute("aria-valuetext", "Overclock " + (on ? "on" : "off"));
    setText($("slide-label"), can() ? "Slide to overclock (+" + v.run.overclock_heat + " heat)" : "Offline: cannot overclock");
  }

  knob.addEventListener("pointerdown", function (event) {
    if (!can() || event.button !== 0) return;
    var box = track.getBoundingClientRect();
    grab = { x: event.clientX, room: box.width - knob.offsetWidth, id: event.pointerId };
    dragged = false;
    try { knob.setPointerCapture(event.pointerId); } catch (e) { /* the move events still arrive */ }
  });
  knob.addEventListener("pointermove", function (event) {
    if (!grab || event.pointerId !== grab.id) return;
    var moved = event.clientX - grab.x;
    if (Math.abs(moved) > 6) dragged = true;
    if (dragged) place(moved / grab.room * 100);
  });
  knob.addEventListener("pointerup", function () {
    if (!grab) return;
    grab = null;
    if (dragged && value >= 92) arm();
    else place(0);
  });
  knob.addEventListener("pointercancel", function () { grab = null; place(0); });
  // A press without a slide asks first; the Confirm button is at the other end, so a double tap cannot reach it.
  knob.addEventListener("click", function (event) {
    if (dragged) { dragged = false; event.preventDefault(); return; }
    if (!can()) return;
    confirming = true;
    render();
    $("slide-yes").focus({ preventScroll: true });
  });
  knob.addEventListener("keydown", function (event) {
    var step = { ArrowRight: 25, ArrowUp: 25, ArrowLeft: -25, ArrowDown: -25, End: 100, Home: -100 }[event.key];
    if (step === undefined || !can()) return;
    event.preventDefault();
    place(value + step);
    if (value >= 100) arm();
  });
  knob.addEventListener("blur", function () { if (!grab) place(0); });
  $("slide-yes").addEventListener("click", arm);
  $("slide-no").addEventListener("click", function () { confirming = false; render(); knob.focus({ preventScroll: true }); });
  $("slide-off").addEventListener("click", function () {
    if (A.ui.overclock) A.toggleOverclock();
    knob.focus({ preventScroll: true });
  });
  A.renderers.push(render);
})();
