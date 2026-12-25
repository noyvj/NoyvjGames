/* Continuum, phone layout -- R4-COMO-8: pull down on the grip at the top of the scene, then tap the tick to advance
 * one season. Nothing happens without the tick (a pull only arms it), a tap on the grip does the same as a pull, and
 * it disarms by itself after a few seconds.
 */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT === "pc" || !window.ContinuumUI || !window.ContinuumScenePhone) return;
  const UI = window.ContinuumUI;
  const Scene = window.ContinuumScenePhone;
  const ARM_AFTER = 56; // px of pull
  let wrap = null, grip = null, confirm = null, timer = 0, start = null, pulled = false;

  function disarm(focus) {
    clearTimeout(timer);
    if (confirm) confirm.hidden = true;
    if (focus && grip) grip.focus({ preventScroll: true });
  }

  function arm() {
    confirm.hidden = false;
    confirm.querySelector("button").focus({ preventScroll: true });
    clearTimeout(timer);
    timer = setTimeout(() => disarm(false), 7000);
  }

  function release() {
    start = null;
    grip.style.transform = "";
    grip.classList.remove("cx-pull--ready");
  }

  function build() {
    const stage = document.getElementById("visual-stage");
    wrap = UI.el("div", "cx-pull");
    wrap.id = "cx-pull";
    wrap.hidden = true;
    grip = UI.button("\u21e3 Pull for next season", () => { if (!pulled) arm(); pulled = false; }, "cx-pull-grip");
    grip.id = "cx-pull-grip";
    grip.addEventListener("pointerdown", (e) => {
      start = e.clientY;
      pulled = false;
      grip.setPointerCapture(e.pointerId);
    });
    grip.addEventListener("pointermove", (e) => {
      if (start === null) return;
      const distance = Math.max(0, Math.min(90, e.clientY - start));
      if (distance > 8) pulled = true; // a pull is not also a tap
      grip.style.transform = "translateY(" + distance + "px)";
      grip.classList.toggle("cx-pull--ready", distance >= ARM_AFTER);
    });
    grip.addEventListener("pointerup", (e) => {
      const far = start !== null && e.clientY - start >= ARM_AFTER;
      release();
      if (far) arm();
    });
    grip.addEventListener("pointercancel", () => { release(); pulled = false; });
    confirm = UI.el("div", "cx-pull-confirm");
    confirm.id = "cx-pull-confirm";
    confirm.hidden = true;
    const yes = UI.button("\u2713 Advance season", () => { disarm(true); UI.toast(UI.call("advance_one_season")); });
    yes.id = "cx-pull-yes";
    const no = UI.button("\u2715", () => disarm(true));
    no.setAttribute("aria-label", "Do not advance");
    confirm.append(yes, no);
    confirm.addEventListener("keydown", (e) => { if (e.key === "Escape") { e.stopPropagation(); disarm(true); } });
    wrap.append(grip, confirm);
    stage.appendChild(wrap);
    Scene.onChange((on) => { wrap.hidden = !on; disarm(false); });
    wrap.hidden = !Scene.on();
  }

  UI.ready(build);
})();
