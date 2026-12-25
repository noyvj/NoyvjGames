/* R4-PC-2: the Night Forest look: a dark, faceted forest where fireflies and eight night animals come out. */
(function () {
  "use strict";
  const grove = window.CanopyGrove;
  if (!grove) return;
  grove.register({
    id: "night", order: 15, icon: "\uD83C\uDF19", title: "Night Forest",
    render(body) {
      const el = grove.el;
      const state = grove.json("night_json");
      body.append(el("p", { text: "Switch the forest to night. Animals that only come out after dark show on plots with wildlife; select one to add it to your log. The forest grows exactly as by day." }),
        grove.button(state.on ? "Back to daylight" : "Go out at night", () => { grove.call("set_night", !state.on); grove.redraw(); grove.refresh(); }, { id: "night-toggle", "aria-pressed": String(state.on) }),
        el("ul", { class: "grove-list-plain" }, ...state.animals.map((a) => el("li", { text: a.seen ? a.icon + " " + a.name : "\u2610 ???" }))),
        el("p", { class: "grove-count", text: "Night animals met: " + state.animals.filter((a) => a.seen).length + " of " + state.animals.length }));
    },
  });
})();
