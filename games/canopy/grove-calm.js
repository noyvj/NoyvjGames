/* R4-PC-3: Quiet Grove, a calm mode. No requests, no hazards, no clearing: just tending and watching. */
(function () {
  "use strict";
  const grove = window.CanopyGrove;
  if (!grove) return;
  grove.register({
    id: "quiet", order: 10, icon: "🤫", title: "Quiet Grove",
    render(body) {
      const state = grove.json("quiet_grove_json");
      body.append(grove.el("p", { text: "A calm mode. No community requests, no fire, flood, blight or timber company, and nothing can be cleared. Tend, replant and watch: growth counts toward your totals as usual." }));
      const button = grove.button(state.on ? "Leave the Quiet Grove" : "Enter the Quiet Grove", () => {
        grove.call("set_quiet_grove", !state.on);
        grove.refresh();
      }, { id: "quiet-toggle", "aria-pressed": String(state.on), disabled: !state.on && !!state.blocked });
      body.append(button, grove.el("p", { text: state.blocked && !state.on ? state.blocked : state.on ? "Quiet Grove is on." : "Quiet Grove is off." }));
    },
  });
})();
