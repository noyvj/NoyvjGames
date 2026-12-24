// Phone layout only: turned sideways, the page becomes a workshop, with the loop diagram (and Advance Cycle) on the left
// and only the investments on the right. A button there leaves it, and "Workshop view" brings it back.
(function () {
  "use strict";
  const bus = window.LoopBus;
  const tools = window.LoopPhone;
  const advance = document.getElementById("advance-cycle-button");
  if (!bus || !tools || !advance) return;
  const el = bus.el;
  const wide = window.matchMedia("(orientation: landscape) and (max-height: 500px) and (max-width: 960px)");
  let left = false; // the player chose the ordinary page for now
  let home = null;
  let bench = null;
  let tab = null;

  const numbers = el("p", { class: "loop-bench-numbers", role: "status" });
  const go = el("button", { type: "button", class: "primary", id: "loop-bench-advance", text: "Advance Cycle", onclick: () => advance.click() });
  const leave = el("button", { type: "button", class: "secondary", id: "loop-bench-leave", text: "Whole page", onclick: () => { left = true; apply(); } });
  const back = el("button", { type: "button", class: "secondary", id: "loop-bench-back", text: "Workshop view", onclick: () => { left = false; apply(); } });
  back.hidden = true;

  function apply() {
    if (!tools.view) return;
    const fits = wide.matches && tools.phone();
    const on = fits && !left;
    back.hidden = !fits || on;
    if (!bench) {
      if (!fits) return;
      home = document.createComment("loop ring home");
      tools.view.before(home);
      bench = el("div", { id: "loop-bench", role: "region", "aria-label": "Loop diagram" }, numbers, el("div", { class: "loop-bench-actions" }, go, leave));
      bench.hidden = true;
      document.body.append(bench, back);
    }
    if (on === !bench.hidden) return;
    bench.hidden = !on;
    document.body.classList.toggle("loop-workshop", on);
    if (on) numbers.after(tools.view); else home.after(tools.view);
    if (on) toInvest();
    else if (window.LoopDock && tab) window.LoopDock.show(tab, true);
  }

  // A narrow sideways phone also has the tabs: show Invest while here (the player's tab comes back after).
  function toInvest() {
    const now = document.body.getAttribute("data-loop-active");
    if (window.LoopDock && now && now !== "invest") { tab = now; window.LoopDock.show("invest", true); }
    setTimeout(() => document.getElementById("circularity").scrollIntoView({ block: "start" }), 0);
  }
  // The tabs are built a moment after the first redraw.
  new MutationObserver(() => {
    if (bench && !bench.hidden && document.body.getAttribute("data-loop-active") !== "invest") toInvest();
  }).observe(document.body, { attributes: true, attributeFilter: ["data-loop-active"] });

  function draw(state) {
    apply();
    if (!state) return;
    numbers.textContent = "Cycle " + state.cycle + " · Funds " + Math.round(state.funds) + " · " +
      Math.floor(state.fraction * 100 + 1e-6) + "% circular";
    go.disabled = advance.disabled;
  }

  tools.drawn.push(draw);
  if (wide.addEventListener) wide.addEventListener("change", () => { left = false; apply(); });
})();
