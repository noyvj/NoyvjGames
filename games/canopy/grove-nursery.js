/* R4-PC-26: the nursery. Three matching seedlings merge into a rarer kind. */
(function () {
  "use strict";
  const grove = window.CanopyGrove;
  if (!grove) return;
  let message = "";
  grove.register({
    id: "nursery", order: 100, icon: "\uD83C\uDF31", title: "Seed nursery",
    render(body) {
      const el = grove.el;
      const state = grove.json("nursery_json");
      body.append(el("p", { text: "Every time you replant or tend a plot you keep a seedling of that kind. Three of a kind merge into a rarer one." }));
      state.rows.forEach((row) => {
        const line = el("div", { class: "grove-row nursery-row" });
        row.kinds.forEach((kind, tier) => {
          line.append(el("span", { class: "nursery-kind", text: (kind.known ? kind.name : "???") + " \u00d7" + kind.count }));
          if (tier < 2) {
            line.append(grove.button("Merge 3 \u2192", () => {
              if (grove.call("nursery_merge", row.species, tier)) message = "Three " + kind.name + " became a " + row.kinds[tier + 1].name + ".";
              grove.refresh();
            }, { id: "merge-" + row.species + "-" + tier, disabled: kind.count < 3, "aria-label": "Merge three " + kind.name }));
          }
        });
        body.append(line);
      });
      body.append(el("p", { role: "status", text: message }), el("p", { class: "grove-count", text: "Merges: " + state.merges + " \u00b7 rare kinds found: " + state.rare + " of " + state.rare_total }));
    },
  });
})();
