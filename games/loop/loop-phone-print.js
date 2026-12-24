// Phone layout only: a "Large print" setting that makes the ring's names and flow numbers, and the chain's labels,
// much bigger while the whole diagram still fits the screen. A browser preference, never in a save.
(function () {
  "use strict";
  const bus = window.LoopBus;
  const tools = window.LoopPhone;
  const reset = document.getElementById("settings-reset-button");
  if (!bus || !tools || !reset) return;
  const el = bus.el;
  const KEY = "loop-large-print";
  const NAMES = { repair: "Repair", reuse: "Reuse", recycle: "Recycle" };
  let on = bus.load(KEY, false) === true;

  const box = el("input", { type: "checkbox", id: "loop-large-print-checkbox", onchange: (e) => set(e.target.checked) });
  reset.closest(".settings-row").before(el("div", { class: "settings-row loop-print-row" },
    el("label", { class: "settings-checkbox-label", for: "loop-large-print-checkbox" }, box, "Large print for the ring and the chain")));

  function set(value) {
    on = value;
    box.checked = value;
    bus.store(KEY, value);
    document.body.classList.toggle("loop-large-print", value);
  }

  reset.addEventListener("click", () => set(false));
  set(on);
  tools.ready.push(() => window.LoopRing.MEASURES.forEach((m) => {
    window.LoopRing.node(m).querySelector(".loop-ring-label").setAttribute("data-name", NAMES[m]);
  }));
})();
