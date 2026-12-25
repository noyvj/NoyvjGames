/* Continuum, phone layout -- R4-COMO-9: half-asleep mode. The city dims and only two big buttons stay: one
 * suggested action and "Next season". "Wake up" (or Escape) brings everything back.
 */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT === "pc" || !window.ContinuumUI || !window.ContinuumScenePhone) return;
  const UI = window.ContinuumUI;
  const Scene = window.ContinuumScenePhone;
  let veil = null, toggle = null, text = null, act = null, suggestion = null;

  function draw() {
    if (!veil || veil.hidden) return;
    suggestion = UI.json("inspect_suggestion");
    if (!suggestion) return;
    text.textContent = suggestion.text;
    act.hidden = !suggestion.action;
    act.textContent = suggestion.action === "study" ? "Study it" : suggestion.action === "build" ? "Build it" : "Send them";
  }

  function set(on) {
    if (!veil) return;
    veil.hidden = !on;
    document.body.classList.toggle("cx-sleeping", on);
    if (on) { draw(); (act.hidden ? veil.querySelector("#cx-sleep-next") : act).focus({ preventScroll: true }); }
    else if (UI.visible(toggle)) toggle.focus({ preventScroll: true });
  }

  function perform() {
    if (!suggestion) return;
    const done = suggestion.action === "study" ? UI.call("inspect_study", suggestion.id)
      : UI.call("inspect_action", suggestion.id, suggestion.action);
    UI.toast(done);
    draw();
  }

  function build() {
    const stage = document.getElementById("visual-stage");
    toggle = UI.button("\ud83d\ude34 Half-asleep", () => set(true));
    toggle.id = "cx-sleep-toggle";
    Scene.bar().appendChild(toggle);
    veil = UI.el("div", "cx-sleep");
    veil.id = "cx-sleep";
    veil.hidden = true;
    veil.setAttribute("role", "group");
    veil.setAttribute("aria-label", "Half-asleep mode");
    text = UI.el("p", "cx-sleep-text");
    text.setAttribute("role", "status");
    act = UI.button("", perform, "cx-sleep-big");
    act.id = "cx-sleep-act";
    const next = UI.button("Next season", () => { UI.toast(UI.call("advance_one_season")); draw(); }, "cx-sleep-big");
    next.id = "cx-sleep-next";
    const wake = UI.button("Wake up", () => set(false), "cx-sleep-wake");
    wake.id = "cx-sleep-wake";
    veil.append(text, act, next, wake);
    veil.addEventListener("keydown", (e) => { e.stopPropagation(); if (e.key === "Escape") set(false); });
    stage.appendChild(veil);
    Scene.onChange((on) => { if (!on) set(false); });
    UI.onRender(draw);
  }

  UI.ready(build);
})();
