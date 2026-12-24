// Desktop only: a goal bar pinned at the top of the decisions column, with three circular-share markers you set
// yourself (40, 60 and 80 percent to start). A reached marker gets a tick. A browser preference, never in a save.
(function () {
  "use strict";
  const bus = window.LoopBus;
  const side = window.NOYVJ_PC_ZONES && window.NOYVJ_PC_ZONES.side;
  const game = document.getElementById("game");
  if (!bus || !bus.pc || !game || !side) return;
  const el = bus.el;
  const KEY = "loop-goals";
  const clamp = (v) => Math.max(1, Math.min(100, Math.round(v)));
  const stored = bus.load(KEY, null);
  const goals = Array.isArray(stored) && stored.length === 3 && stored.every(Number.isFinite) ? stored.map(clamp) : [40, 60, 80];
  let now = 0;

  const fill = el("span", { class: "loop-goal-fill" });
  const marks = goals.map(() => el("span", { class: "loop-goal-mark", "aria-hidden": "true" }));
  const track = el("div", { class: "loop-goal-track", role: "progressbar", "aria-label": "Circular share this cycle", "aria-valuemin": "0", "aria-valuemax": "100" }, fill, ...marks);
  const inputs = goals.map((goal, i) => el("input", {
    type: "number", min: "1", max: "100", value: goal, class: "loop-goal-input", "aria-label": "Goal " + (i + 1) + ", percent circular",
    onchange: (e) => {
      const value = Number(e.target.value);
      if (Number.isFinite(value) && e.target.value !== "") goals[i] = clamp(value);
      e.target.value = goals[i];
      bus.store(KEY, goals);
      draw();
    },
  }));
  const states = goals.map(() => el("span", { class: "loop-goal-state" }));
  const title = el("span", { class: "loop-goal-title" });
  game.append(el("div", { id: "loop-goal-bar", class: "loop-goal-bar", role: "group", "aria-label": "Your circular goals" },
    title, track, el("div", { class: "loop-goal-rows" }, ...goals.map((g, i) => el("label", { class: "loop-goal" }, states[i], inputs[i], "%")))));
  side.splice(side.indexOf("#advance-cycle-button") + 1, 0, "#loop-goal-bar");

  function draw() {
    title.textContent = "Circular now " + now + "% · your goals";
    fill.style.width = now + "%";
    track.setAttribute("aria-valuenow", now);
    goals.forEach((goal, i) => {
      const reached = now >= goal;
      marks[i].style.left = goal + "%";
      marks[i].textContent = reached ? "✓" : "▲";
      marks[i].classList.toggle("loop-goal-mark--reached", reached);
      states[i].textContent = reached ? "✓" : "○";
      states[i].title = reached ? "Reached" : "Not yet";
    });
  }

  draw();
  bus.onRender(() => {
    const state = bus.read("ring_state");
    if (state) { now = Math.floor(state.fraction * 100 + 1e-6); draw(); }
  });
})();
