/* R4-PC-16: the routine card. Pick three chores; a strip ticks them off each visit. */
(function () {
  "use strict";
  const grove = window.CanopyGrove;
  if (!grove) return;
  const strip = grove.el("p", { id: "routine-strip", class: "routine-strip", "aria-live": "polite" });
  strip.hidden = true;
  const panel = document.getElementById("action-panel");
  if (panel) panel.appendChild(strip);

  function drawStrip() {
    const state = grove.json("routine_json");
    if (!state) return;
    const picked = state.chores.filter((c) => c.picked);
    strip.hidden = !picked.length;
    const text = "Routine: " + picked.map((c) => (c.done ? "\u2611 " : "\u2610 ") + c.label.replace(/ \(.*/, "")).join("  ") +
      (state.complete ? "  \u2014 done for this visit" : "");
    if (strip.textContent !== text) {
      strip.textContent = text;
      if (grove.isOpen("routine")) grove.refresh();
    }
  }
  grove.register({
    id: "routine", order: 20, icon: "\u2611\uFE0F", title: "Routine card",
    render(body) {
      const state = grove.json("routine_json");
      body.append(grove.el("p", { text: "Pick three chores for a calm routine. They tick themselves as you do them, and start fresh each visit." }));
      state.chores.forEach((chore) => {
        body.append(grove.button((chore.picked ? (chore.done ? "\u2611 " : "\u2610 ") : "+ ") + chore.label, () => {
          grove.call("routine_toggle", chore.id);
          drawStrip();
          grove.refresh();
        }, { id: "chore-" + chore.id, "aria-pressed": String(chore.picked), disabled: !chore.picked && state.picked.length >= 3 }));
      });
      body.append(grove.el("p", { class: "grove-count", text: "Routines completed: " + state.routines }));
    },
  });
  grove.everySecond(drawStrip);
  drawStrip();
})();
