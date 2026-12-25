/* R4-PC-11 and R4-PC-24: branching stories. Every choice can be rewound; nothing is timed. */
(function () {
  "use strict";
  const grove = window.CanopyGrove;
  if (!grove) return;

  function tale(body, id) {
    const el = grove.el;
    const state = grove.json("tale_json", id);
    body.append(el("p", { class: "species-note", text: state.intro }), el("p", { class: "tale-text", role: "status", tabindex: "-1", id: "tale-text-" + id, text: state.text }));
    if (state.end) body.append(el("p", { class: "grove-count", text: "An ending: " + state.end }));
    body.append(el("div", { class: "tale-choices" }, ...state.choices.map((label, i) =>
      grove.button(label, () => { grove.call("tale_choose", id, i); grove.refresh(); document.getElementById("tale-text-" + id).focus(); }, { id: "tale-" + id + "-" + i }))));
    body.append(el("div", { class: "grove-row" },
      grove.button("Rewind one choice", () => { grove.call("tale_back", id); grove.refresh(); }, { id: "tale-back-" + id, disabled: state.step < 2 }),
      grove.button("Start again", () => { grove.call("tale_restart", id); grove.refresh(); }, { id: "tale-again-" + id, disabled: state.step < 2 })),
      el("p", { text: "Endings found: " + state.found + " of " + state.total }));
  }

  grove.register({
    id: "story", order: 170, icon: "\uD83D\uDD6F\uFE0F", title: "The Long Stand",
    render(body) { tale(body, "ranger"); },
  });
  window.CanopyGrove.tale = tale;
})();
