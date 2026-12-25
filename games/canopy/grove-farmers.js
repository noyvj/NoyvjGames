/* R4-PC-12: farmer partners. Python holds the farms and checklists; this draws the cards and practice boards. */
(function () {
  "use strict";
  const grove = window.CanopyGrove;
  if (!grove) return;
  let chosen = null;

  /* Arrow keys move between squares; Enter, Space or a tap changes one. */
  function arrows(event, index, cols, total) {
    const step = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -cols, ArrowDown: cols }[event.key];
    if (step === undefined) return;
    event.preventDefault();
    event.stopPropagation();
    const next = index + step;
    if (next < 0 || next >= total || (Math.abs(step) === 1 && Math.floor(next / cols) !== Math.floor(index / cols))) return;
    const button = document.getElementById("farm-square-" + next);
    if (button) button.focus();
  }

  grove.register({
    id: "farmers", order: 17, icon: "🚜", title: "Farmer partners",
    render(body) {
      const data = grove.json("farmers_json");
      body.append(grove.el("p", { text: "Three neighbours would like help planning their own land. Try things on the practice board; nothing is marked against you and your forest is not touched." }),
        grove.el("p", { class: "grove-count", text: "Plans that suit their farmer: " + data.suited + " of " + data.farmers.length }));
      data.farmers.forEach((farm) => {
        const open = chosen === farm.id;
        const card = grove.el("div", { class: "nursery-row" },
          grove.el("p", {}, grove.el("strong", { text: farm.name }), grove.el("span", { text: ", " + farm.land + (farm.suited ? " · ✓ planned" : "") })),
          grove.el("p", { text: farm.request }),
          grove.el("p", {}, grove.el("em", { text: "“" + farm.reason + "”" })),
          grove.button(open ? "Put the plan away" : "Plan with " + farm.name, () => { chosen = open ? null : farm.id; grove.refresh(); }, { id: "farm-open-" + farm.id, "aria-expanded": String(open) }));
        body.append(card);
        if (!open) return;
        const board = grove.el("div", { class: "farm-board", role: "group", "aria-label": farm.name + "'s land, north at the top. Tap a square to change it: tree, hedge, empty." });
        board.style.gridTemplateColumns = "repeat(" + farm.cols + ", minmax(0, 1fr))";
        farm.squares.forEach((square, index) => {
          const button = grove.el("button", { id: "farm-square-" + index, class: "farm-square farm-square--" + square.kind.replace(/ /g, "-") + (square.plant ? " farm-square--planted" : ""),
            "aria-label": square.label, "aria-disabled": square.open ? null : "true", text: square.icon });
          button.addEventListener("click", () => { if (square.open) { grove.call("farm_tap", farm.id, index); grove.refresh(); } });
          button.addEventListener("keydown", (event) => arrows(event, index, farm.cols, farm.squares.length));
          board.append(button);
        });
        body.append(grove.el("p", { class: "species-note", text: "North is at the top. Tap a square: tree, then hedge, then empty." }), board,
          grove.el("ul", { class: "grove-list-plain", id: "farm-checks", "aria-live": "polite" }, ...farm.checks.map((c) => grove.el("li", { text: (c.met ? "✓ " : "○ ") + c.text }))),
          grove.el("p", { role: "status", text: farm.met ? farm.name + " is happy with this plan." : "Still being planned." }),
          grove.button("Clear the board", () => { grove.call("farm_clear", farm.id); grove.refresh(); }, { id: "farm-clear" }));
      });
    },
  });
})();
