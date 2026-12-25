// Phone layout only. R4-GRMO-10: press and hold any gauge for a sheet with a plain-words explanation and its last five
// values. A tap alternative: the "What do these numbers mean?" button lists them all; a focused gauge opens on Enter.
(function () {
  "use strict";
  const View = window.GridView;
  const Sheet = window.GridSheet;
  if (!View || View.isPc || !Sheet) return;
  const phone = window.matchMedia("(max-width: 640px)");
  const HOLD_MS = 500;
  const percent = (value) => `${Math.round(value * 100)}%`;
  const round = (value) => View.number(value);
  const fromRounds = (pick) => (data) => data.rounds.slice(-5).map((row) => [row.round, pick(row)]);
  // The history lists hold one value per played round, newest last.
  const fromHistory = (key, format) => (data) => {
    const values = data.history[key].slice(-5);
    return values.map((value, index) => [data.round - values.length + index, format(value)]);
  };

  const GAUGES = {
    gap: {
      name: "Supply against demand", on: ["m-strip-funds-gap", "needle-gauge"],
      text: "Demand is what the city needs this round. Supply is what your standing plants can make. Short means revenue is capped at what you can supply.",
      now: (d) => `${round(d.capacity)} supply for ${round(d.demand)} demand`,
      past: fromRounds((row) => `${round(row.supply)} for ${round(row.demand)}`),
    },
    demand: {
      name: "Demand", on: ["demand-display"],
      text: "The power the city needs this round. It grows every round; Demand Response slows the growth.",
      now: (d) => round(d.demand), past: fromRounds((row) => round(row.demand)),
    },
    capacity: {
      name: "Capacity", on: ["capacity-display"],
      text: "The most power your standing generators can make in a round. Batteries store power and are not counted.",
      now: (d) => round(d.capacity), past: fromRounds((row) => round(row.supply)),
    },
    funds: {
      name: "Funds", on: ["funds-display", "m-strip-funds"],
      text: "Money for building and maintaining. You earn it at the end of a round for each unit of demand you meet.",
      now: (d) => round(d.funds), past: fromHistory("funds", round),
    },
    emissions: {
      name: "Emissions", on: ["emissions-display", "emissions-meter", "m-emissions"],
      text: "Everything your coal and gas have put out so far. It only goes up, and the more there is, the likelier and worse disruptions are.",
      now: (d) => round(d.emissions), past: fromHistory("emissions", round),
    },
    risk: {
      name: "Disruption risk", on: ["disruption-risk-display"],
      text: "The chance that the grid is disrupted next round. It comes from total emissions.",
      now: (d) => percent(d.risk), past: fromHistory("risk", percent),
    },
    fossil: {
      name: "Fossil share", on: ["fossil-share-display"],
      text: "How much of your generating capacity is coal or gas.",
      now: (d) => percent(d.fossil_share), past: fromHistory("clean", (clean) => percent(1 - clean)),
    },
    score: {
      name: "Clean-grid score", on: ["score-display", "score-meter"],
      text: "The average clean share of your grid over every round played, so a late sprint cannot erase a dirty start.",
      now: (d) => round(d.score), past: fromHistory("clean", (clean) => `${percent(clean)} clean`),
    },
  };

  function explain(key) {
    const gauge = GAUGES[key];
    Sheet.open(gauge.name, (body) => {
      const data = View.data;
      if (!data) { // the game engine is still loading
        body.replaceChildren(View.el("p", null, "Still loading. Try again in a moment."));
        return;
      }
      const past = gauge.past(data).reverse();
      const list = View.el("ul", "m-gauge-values");
      for (const [number, value] of past) list.appendChild(View.el("li", null, `Round ${number}: ${value}`));
      body.replaceChildren(
        View.el("p", null, gauge.text),
        View.el("p", "m-gauge-now", `Now: ${gauge.now(data)}`),
        View.el("p", null, past.length ? "Last five rounds, newest first:" : "No rounds played yet, so there is no history."),
        list,
      );
    });
  }

  function chooser() {
    Sheet.open("What do these numbers mean?", (body) => {
      if (body.querySelector("[data-gauge]")) return;
      body.replaceChildren(...Object.entries(GAUGES).map(([key, gauge]) => {
        const button = View.el("button", "secondary", gauge.name);
        button.type = "button";
        button.dataset.gauge = key;
        button.addEventListener("click", () => explain(key));
        return button;
      }));
    });
  }

  let timer = null;
  let held = false;
  function cancel() {
    clearTimeout(timer);
    timer = null;
  }

  function wire(element, key) {
    if (!element) return;
    element.classList.add("m-gauge");
    if (!element.matches("button")) element.tabIndex = 0;
    let start = null;
    element.addEventListener("pointerdown", (event) => {
      if (!phone.matches || !event.isPrimary) return;
      cancel();
      held = false;
      start = { x: event.clientX, y: event.clientY };
      timer = setTimeout(() => { held = true; explain(key); }, HOLD_MS);
    });
    element.addEventListener("pointermove", (event) => {
      if (timer && Math.hypot(event.clientX - start.x, event.clientY - start.y) > 10) cancel();
    });
    for (const name of ["pointerup", "pointercancel", "pointerleave"]) element.addEventListener(name, cancel);
    element.addEventListener("contextmenu", (event) => { if (phone.matches) event.preventDefault(); });
    // The click that ends a hold does nothing else (the strip's chip would open its own sheet).
    element.addEventListener("click", (event) => {
      if (!held) return;
      held = false;
      event.stopImmediatePropagation();
    }, true);
    element.addEventListener("keydown", (event) => {
      if (event.key === "Enter" && phone.matches && !element.matches("button")) { event.preventDefault(); explain(key); }
    });
  }

  const meter = (barId) => {
    const bar = document.getElementById(barId);
    return bar && bar.parentNode;
  };
  const extra = { "emissions-meter": meter("emissions-bar"), "score-meter": meter("score-bar"), "m-strip-funds-gap": document.getElementById("m-strip-gap") };
  for (const [key, gauge] of Object.entries(GAUGES)) {
    for (const id of gauge.on) wire(extra[id] || document.getElementById(id), key);
  }

  const help = View.el("button", "secondary m-gauge-help m-only", "ⓘ What do these numbers mean?");
  help.type = "button";
  help.id = "m-gauge-help";
  help.addEventListener("click", chooser);
  const status = document.getElementById("status");
  if (status) status.prepend(help);
})();
