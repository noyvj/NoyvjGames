// R4-SO-7 early ecology warning, R4-SO-8 time until affordable, R4-SO-14 buy one / ten / max, R4-SO-12 status.
(function () {
  "use strict";
  const ft = window.SolFt;
  const ui = window.SolUI;
  const el = ft.el;
  const WORLDS = ["Earth", "Mars", "Moon", "Venus", "AsteroidBelt", "Pluto", "JupiterMoons", "SaturnMoons"];
  const BUTTONS = ["buy-generator-button", "buy-recycler-button", "buy-trade-route-button", "buy-sky-city-button"];
  const settings = { warn: ui.get("sol-eco-warning", true), waits: ui.get("sol-wait-times", true) };

  // The line that goes right after a button (made once, then only its text changes).
  function note(after, cls, text) {
    let line = after.nextElementSibling;
    if (!line || !line.classList.contains(cls)) {
      line = el("p", { class: cls });
      after.after(line);
    }
    if (line.textContent !== text) line.textContent = text;
    line.hidden = !text;
  }

  function hints() {
    const data = ft.read("hints");
    const prefix = ft.prefix(data.world);
    const status = document.getElementById(prefix + "ecology-status");
    if (status) note(status, "ft-warn", settings.warn && data.warning ? "⚠ " + data.warning : "");
    BUTTONS.forEach((suffix) => {
      const button = document.getElementById(prefix + suffix);
      if (button) note(button, "ft-wait", settings.waits ? data.waits[suffix] || "" : "");
    });
    document.querySelectorAll("#research-node-list button[data-node]").forEach((button) => {
      note(button, "ft-wait", settings.waits ? data.research[button.getAttribute("data-node")] || "" : "");
    });
  }

  function stepper(step) {
    document.querySelectorAll(".ft-step button").forEach((button) => {
      button.setAttribute("aria-pressed", String(button.dataset.step === String(step)));
    });
  }
  function choose(step) {
    ui.set("sol-buy-step", step);
    ui.call("ft_action", "buy", "step", String(step));
    stepper(step);
    hints();
  }

  ft.register({
    id: "status", title: "Status", group: "Help", about: "The whole system in three sentences",
    render(body, data) {
      body.append(el("div", { role: "status", "aria-live": "polite" }, data.sentences.map((s) => ft.para(s))));
    },
  });

  ui.ready.then(() => {
    WORLDS.forEach((world) => {
      const first = document.getElementById(ft.prefix(world) + "buy-generator-button");
      if (!first) return;
      const group = el("div", { class: "ft-step", role: "group", "aria-label": "How many to buy" },
        [["1", "One"], ["10", "Ten"], ["0", "Max"]].map(([step, label]) =>
          el("button", { type: "button", class: "secondary", "data-step": step, "aria-pressed": "false", text: label, onclick: () => choose(Number(step)) })));
      first.parentNode.insertBefore(group, first.parentNode.firstChild);
    });
    const saved = ui.get("sol-buy-step", 1);
    choose([1, 10, 0].includes(saved) ? saved : 1);
    ui.addSetting("sol-eco-warning", "Early ecology warning", true, (on) => { settings.warn = on; hints(); });
    ui.addSetting("sol-wait-times", "Show how long until affordable", true, (on) => { settings.waits = on; hints(); });
    ft.every(hints);
    hints();
  });
})();
