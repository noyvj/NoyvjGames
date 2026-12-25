/* R4-PC-21: the carbon balance. Match what a plot takes in with what it gives out, or balance the equation. */
(function () {
  "use strict";
  const grove = window.CanopyGrove;
  if (!grove) return;
  let round = 0;
  let picks = new Set();
  let amounts = { co2: 0, water: 0, oxygen: 0 };
  let message = "";

  grove.register({
    id: "balance", order: 50, icon: "\u2696\uFE0F", title: "Carbon balance",
    render(body) {
      const el = grove.el;
      const state = grove.json("balance_json");
      if (state.round !== round) { round = state.round; picks = new Set(); amounts = { co2: 0, water: 0, oxygen: 0 }; message = ""; }
      let answer;
      if (state.kind === "flows") {
        body.append(el("p", { text: "This plot takes in " + state.target + " units of carbon. Pick where it all goes, so nothing is left over." }));
        body.append(el("div", { class: "grove-row" }, ...state.cards.map((card, i) => grove.button(card.name + " " + card.value, () => {
          if (picks.has(i)) picks.delete(i); else picks.add(i);
          grove.refresh();
        }, { id: "flow-" + i, "aria-pressed": String(picks.has(i)) }))));
        const total = [...picks].reduce((sum, i) => sum + state.cards[i].value, 0);
        body.append(el("p", { text: "Given out and stored: " + total + " of " + state.target }));
        answer = () => [...picks];
      } else {
        const sugar = state.sugar + " C\u2086H\u2081\u2082O\u2086";
        body.append(el("p", { text: state.reverse ? "Respiration: the plot burns " + sugar + ". Balance what goes in and comes out." : "Photosynthesis: the plot builds " + sugar + ". Balance what it needs and gives off." }));
        body.append(el("p", { class: "grove-count", text: state.reverse ? sugar + " + ? O\u2082 \u2192 ? CO\u2082 + ? H\u2082O" : "? CO\u2082 + ? H\u2082O \u2192 " + sugar + " + ? O\u2082" }));
        [["co2", "Carbon dioxide CO\u2082"], ["water", "Water H\u2082O"], ["oxygen", "Oxygen O\u2082"]].forEach(([key, label]) => {
          body.append(el("div", { class: "grove-row" }, el("span", { text: label + ": " + amounts[key] }),
            grove.button("\u2212", () => { amounts[key] = Math.max(0, amounts[key] - 1); grove.refresh(); }, { id: key + "-less", "aria-label": "Less " + label }),
            grove.button("+", () => { amounts[key] = Math.min(30, amounts[key] + 1); grove.refresh(); }, { id: key + "-more", "aria-label": "More " + label }),
            grove.button("+6", () => { amounts[key] = Math.min(30, amounts[key] + 6); grove.refresh(); }, { id: key + "-six", "aria-label": "Six more " + label })));
        });
        const c = amounts.co2, w = amounts.water, o = amounts.oxygen, s = state.sugar;
        const gas = state.reverse ? [6 * s, 12 * s, 6 * s + 2 * o] : [c, 2 * w, 2 * c + w];
        const solid = state.reverse ? [c, 2 * w, 2 * c + w] : [6 * s, 12 * s, 6 * s + 2 * o];
        body.append(el("p", { text: "Atom ledger. Before: C " + gas[0] + ", H " + gas[1] + ", O " + gas[2] + ". After: C " + solid[0] + ", H " + solid[1] + ", O " + solid[2] + "." }));
        answer = () => amounts;
      }
      body.append(el("div", { class: "grove-row" },
        grove.button("Check", () => { message = grove.json("balance_check", JSON.stringify(answer())).text; grove.redraw(); grove.refresh(); }, { id: "balance-check", disabled: state.done }),
        grove.button("Next one", () => { grove.call("balance_next"); grove.refresh(); }, { id: "balance-next", disabled: !state.done })));
      body.append(el("p", { role: "status", text: message }), el("p", { class: "grove-count", text: "Balances solved: " + state.solved }));
    },
  });
})();
