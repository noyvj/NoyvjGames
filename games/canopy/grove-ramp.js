/* R4-PC-25: "start simple". A new keeper may ask for tools to appear a few at a time over the first half hour. */
(function () {
  "use strict";
  const grove = window.CanopyGrove;
  const toolbar = document.querySelector(".game-toolbar");
  if (!grove || !toolbar) return;
  /* What appears at each step, one step every five minutes of play. */
  const STEPS = [
    ["activities, the almanac and forest finds", "#grove-toggle-button, #almanac-toggle-button, #finds-panel"],
    ["adopting, surveying and clear-cutting", "#adopt-plot-button, #specialist-row, #survey-toggle-button, #clear-cut-button"],
    ["the session summary and worked example", "#session-summary-toggle-button, #example-toggle-button"],
    ["contracts, carbon and the forest lab", "#contracts-toggle-button, #carbon-details, #lab-details, #layout-details"],
    ["levels and the seed vault", "#levels-open-button, #vault-toggle-button"],
    ["expeditions", "#expedition-toggle-button"],
  ];
  const style = document.createElement("style");
  style.textContent = STEPS.map(([, selector], step) => selector.split(",").map((one) =>
    Array.from({ length: step + 1 }, (_, stage) => 'html[data-ramp="' + stage + '"] ' + one.trim()).join(", ")).join(", ") + " { display: none !important; }").join("\n");
  document.head.appendChild(style);
  const chip = grove.el("div", { id: "ramp-chip", class: "ramp-chip", role: "status" });
  chip.hidden = true;
  toolbar.after(chip);
  let shown = null;

  function update() {
    grove.call("ramp_second");
    const state = grove.json("ramp_json");
    if (!state) return;
    document.documentElement.setAttribute("data-ramp", String(state.stage));
    const key = state.offer ? "offer" : String(state.stage);
    if (key === shown) return;
    const rose = shown !== null && shown !== "offer" && !state.offer;
    shown = key;
    if (state.offer) {
      chip.replaceChildren(grove.el("span", { text: "New here? Start simple, and tools appear as you go." }),
        grove.button("Start simple", () => { grove.call("ramp_choose", true); shown = null; update(); }, { id: "ramp-yes" }),
        grove.button("Show everything", () => { grove.call("ramp_choose", false); update(); }, { id: "ramp-no" }));
    } else if (state.stage < state.last) {
      chip.replaceChildren(grove.el("span", { text: (rose ? "New: " + STEPS[state.stage - 1][0] + ". " : "Starting simple. ") + "Next in a few minutes: " + STEPS[state.stage][0] + "." }),
        grove.button("Show everything", () => { grove.call("ramp_choose", false); update(); }, { id: "ramp-no" }));
    } else {
      chip.replaceChildren();
    }
    chip.hidden = !chip.childElementCount;
  }
  grove.everySecond(update);
  update();
})();
