/* R4-PC-17: the mystery of the dying plot. Check the soil, the camera trap and the water, then name the cause. */
(function () {
  "use strict";
  const grove = window.CanopyGrove;
  if (!grove) return;
  let note = "";
  grove.register({
    id: "mystery", order: 30, icon: "\uD83D\uDD0D", title: "The dying plot",
    render(body) {
      const state = grove.json("mystery_json");
      const el = grove.el;
      body.append(el("p", { text: "Case " + state.case + ". One plot is dying. Check what you like, compare it with the field notes, then name the cause." }));
      state.samples.forEach((sample) => {
        body.append(el("div", { class: "grove-row" },
          grove.button("Check: " + sample.label, () => { grove.call("mystery_check", sample.id); grove.refresh(); }, { id: "sample-" + sample.id, disabled: !!sample.text || state.solved }),
          el("span", { text: sample.text || "" })));
      });
      const notes = el("details", null, el("summary", { text: "Field notes: what each cause looks like" }),
        el("ul", { class: "grove-list-plain" }, ...state.causes.map((c) => el("li", { text: c.name + ". " + c.note }))));
      body.append(notes, el("p", { text: "Name the cause (check at least one thing first):" }));
      const checked = state.samples.some((s) => s.text);
      body.append(el("div", { class: "grove-row" }, ...state.causes.map((cause) => grove.button(
        (state.wrong.includes(cause.id) ? "\u2717 " : "") + cause.name,
        () => {
          note = grove.call("mystery_answer", cause.id) ? "Solved: " + cause.name + ". The plot can recover." : "Not that one. The evidence points elsewhere.";
          grove.refresh();
        },
        { id: "cause-" + cause.id, disabled: state.solved || !checked || state.wrong.includes(cause.id) }))));
      body.append(el("p", { role: "status", class: "grove-count", text: state.solved ? "Solved: " + state.answer + "." : note }));
      if (state.solved) body.append(grove.button("Next case", () => { note = ""; grove.call("mystery_next"); grove.refresh(); }, { id: "mystery-next" }));
      body.append(el("p", { text: "Cases solved: " + state.solved_total + " \u00b7 causes met: " + state.causes_found + " of " + state.causes_total }));
    },
  });
})();
