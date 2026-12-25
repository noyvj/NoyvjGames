// Phone layout only. R4-GRMO-4: the strip's warning chip opens a sheet of fixes. Every fix presses the page's own
// button, so prices and rules are the game's.
(function () {
  "use strict";
  const View = window.GridView;
  const Sheet = window.GridSheet;
  const Strip = window.GridPhoneStrip;
  if (!View || !Sheet || !Strip) return;

  function fixButton(label, id) {
    const button = View.el("button", "secondary", label);
    button.type = "button";
    button.dataset.fix = id;
    button.disabled = document.getElementById(id).disabled;
    button.addEventListener("click", () => View.press(id));
    return button;
  }

  // The three generators that add the most supply for each fund, cheapest supply first.
  function bestBuilds(data) {
    return data.plants
      .filter((plant) => !plant.storage && !plant.blocked)
      .sort((a, b) => a.cost / a.output - b.cost / b.output)
      .sort((a, b) => Number(b.affordable) - Number(a.affordable))
      .slice(0, 3);
  }

  function draw(body) {
    const data = View.data;
    const state = Strip.gapState(data);
    const need = data.demand + (state.short ? 0 : data.growth) - data.capacity;
    const items = [View.el("p", "m-fix-summary", need > 0
      ? `${state.short ? "This round" : "Next round"} needs ${View.number(need)} more supply. You have ${View.number(data.funds)} funds.`
      : "Demand is covered now. Nothing else is needed.")];
    if (need > 0) {
      for (const plant of bestBuilds(data)) {
        const units = Math.ceil(need / plant.output);
        items.push(fixButton(`${plant.icon} Build ${plant.label} (${View.number(plant.cost)}): +${plant.output} supply, ${units} would close the gap${plant.affordable ? "" : ". Not enough funds yet"}`, `${plant.type}-build-button`));
      }
      items.push(fixButton(`📉 ${document.getElementById("demand-response-button").textContent}: slows demand growth`, "demand-response-button"));
      items.push(View.el("p", null, "You can also advance as you are: revenue is capped at what you can supply."));
    }
    const focused = document.activeElement && document.activeElement.dataset && document.activeElement.dataset.fix;
    body.replaceChildren(...items);
    if (focused) {
      const again = body.querySelector(`[data-fix="${focused}"]:not([disabled])`);
      if (again) again.focus({ preventScroll: true });
    }
  }

  Strip.gap.addEventListener("click", () => Sheet.open("Ways to close the gap", draw));
})();
