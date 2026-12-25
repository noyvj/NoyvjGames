// Phone layout only (hidden above 640px by mobile.css). R4-GRMO-2: a thin top strip with the round, funds and the gap
// between supply and demand. It takes the place of the shared key-stats bar on this game (see boot.js).
(function () {
  "use strict";
  const View = window.GridView;
  if (!View || View.isPc) return;
  const phone = window.matchMedia("(max-width: 640px)");

  const strip = View.el("div", "m-strip m-only");
  strip.id = "m-strip";
  strip.setAttribute("role", "group");
  strip.setAttribute("aria-label", "Round, funds and supply against demand");
  const round = View.el("span", "m-field");
  round.id = "m-strip-round";
  const funds = View.el("span", "m-field");
  funds.id = "m-strip-funds";
  const gap = View.el("button", "m-field m-gap"); // a warning chip when demand is, or soon will be, short (R4-GRMO-4)
  gap.type = "button";
  gap.disabled = true;
  gap.id = "m-strip-gap";
  strip.append(round, funds, gap);
  document.body.appendChild(strip);
  document.body.classList.add("has-m-strip");

  // What the strip says about demand: the round about to be played first, then the one after it.
  function gapState(data) {
    const now = data.capacity - data.demand;
    const next = data.capacity - data.demand - data.growth;
    if (now < 0) return { short: true, text: `⚠ Short ${View.number(-now)}`, next: false };
    if (next < 0) return { short: false, text: `Next round short ${View.number(-next)}`, next: true };
    return { short: false, text: `Spare ${View.number(now)}`, next: false };
  }

  View.on((data) => {
    const state = gapState(data);
    round.textContent = `Round ${data.round}`;
    funds.textContent = `Funds ${document.getElementById("funds-display").textContent.includes("unlimited") ? "∞" : View.number(data.funds)}`;
    gap.textContent = state.short || state.next ? `${state.text} ▸` : state.text;
    gap.disabled = !(state.short || state.next);
    gap.setAttribute("aria-label", gap.disabled ? state.text : `${state.text}. Show ways to fix it.`);
    strip.classList.toggle("m-strip--short", state.short);
  });

  // R4-GRMO-9: emissions as a thin line along the very top edge that fills as they grow.
  const line = View.el("div", "m-emissions m-only");
  line.id = "m-emissions";
  line.setAttribute("role", "meter");
  line.setAttribute("aria-label", "Total emissions");
  line.setAttribute("aria-valuemin", "0");
  const fill = View.el("span", "m-emissions-fill");
  line.appendChild(fill);
  document.body.appendChild(line);
  View.on((data) => {
    const share = Math.min(1, data.emissions / data.emissions_max);
    fill.style.width = `${(share * 100).toFixed(1)}%`;
    line.setAttribute("aria-valuemax", String(data.emissions_max));
    line.setAttribute("aria-valuenow", String(Math.round(Math.min(data.emissions, data.emissions_max))));
    line.setAttribute("aria-valuetext", `${View.number(data.emissions)} emissions`);
    line.title = `Emissions ${View.number(data.emissions)} of ${View.number(data.emissions_max)}`;
  });

  window.GridPhoneStrip = { element: strip, gap, line, phone, gapState };
})();
