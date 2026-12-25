/* R4-PC-24: three voices on one hillside, each with a short branching day. */
(function () {
  "use strict";
  const grove = window.CanopyGrove;
  if (!grove) return;
  let voice = "logger";
  grove.register({
    id: "voices", order: 180, icon: "\uD83D\uDDE3\uFE0F", title: "Three voices",
    render(body) {
      const tales = grove.json("tales_json").filter((t) => t.id !== "ranger");
      body.append(grove.el("p", { text: "One hillside, three days. Live each of them." }),
        grove.el("div", { class: "grove-row" }, ...tales.map((t) => grove.button(t.title + " (" + t.found + "/" + t.total + ")",
          () => { voice = t.id; grove.refresh(); }, { id: "voice-" + t.id, "aria-pressed": String(t.id === voice) }))),
        grove.el("p", { class: "grove-count", text: tales.every((t) => t.found) ? "You have lived all three days at least once." : "Days lived to an ending: " + tales.filter((t) => t.found).length + " of 3" }));
      grove.tale(body, voice);
    },
  });
})();
