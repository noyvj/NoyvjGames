// Phone layout only: the circular share as a large number pinned under the numbers strip. Its band changes the colour,
// the stripe pattern and the word together, so it never leans on colour alone.
(function () {
  "use strict";
  const bus = window.LoopBus;
  const tools = window.LoopPhone;
  if (!bus || !tools) return;
  const BANDS = [[100, "closed", "Closed"], [75, "near", "Nearly closed"], [50, "half", "Half way"], [25, "start", "Starting"], [0, "line", "Straight line"]];
  const number = bus.el("strong", { class: "loop-pin-number" });
  const word = bus.el("span", { class: "loop-pin-word" });
  const pin = bus.el("div", { id: "loop-pin", class: "loop-pin", role: "group", "aria-label": "Circular share this cycle" },
    bus.el("span", { class: "loop-pin-plate" }, number, word));
  document.body.append(pin);

  tools.drawn.push((state) => {
    const percent = Math.floor(state.fraction * 100 + 1e-6);
    const band = BANDS.find(([from]) => percent >= from);
    pin.setAttribute("data-band", band[1]);
    number.textContent = percent + "%";
    word.textContent = "circular · " + band[2];
  });
})();
