/* R4-PC-27: your adopted tree has a favourite gift and one it dislikes. It hints; you guess. */
(function () {
  "use strict";
  const grove = window.CanopyGrove;
  if (!grove) return;
  let message = "";
  grove.register({
    id: "friend", order: 150, icon: "\uD83E\uDD0D", title: "Your tree",
    render(body) {
      const el = grove.el;
      const state = grove.json("friend_json");
      if (!state.adopted) {
        body.append(el("p", { text: "Adopt a standing tree first: select its plot and choose Adopt. Then come back to get to know it." }),
          el("p", { class: "grove-count", text: "Gifts in your satchel: " + state.stock + " (each Tend gathers one)" }));
        return;
      }
      body.append(el("p", { text: "Your tree at " + state.label + ". " + state.hint }), el("p", { text: state.sour }),
        el("p", { class: "grove-count", "aria-label": "Friendship " + state.hearts + " of " + state.max, text: "\u2665".repeat(state.hearts) + "\u2661".repeat(state.max - state.hearts) + " growth +" + state.bonus + "%" }),
        el("div", { class: "grove-row" }, ...state.gifts.map((gift) => grove.button("Offer " + gift, () => {
          const result = grove.call("give_gift", gift);
          message = { favourite: "It loves that. Two hearts.", liked: "It accepts. One heart.", dislike: "It turns its leaves away. You keep the " + gift + "." }[result] || "";
          grove.redraw();
          grove.refresh();
        }, { id: "gift-" + gift.replace(" ", "-"), disabled: !state.stock || state.waiting || state.hearts >= state.max }))),
        el("p", { role: "status", text: message || (state.waiting ? "It has had a gift this season. Come back next season." : "") }),
        el("ul", { class: "grove-list-plain" }, ...state.perks.map((perk) => el("li", { text: (perk.got ? "\u2611 " : "\u2610 ") + perk.at + " hearts: " + perk.name }))),
        el("p", { text: "Gifts in your satchel: " + state.stock + " (each Tend gathers one) \u00b7 given: " + state.given }));
    },
  });
})();
