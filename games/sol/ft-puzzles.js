// R4-SO-13: the rescue worlds.
(function () {
  "use strict";
  const ft = window.SolFt;

  ft.register({
    id: "rescue", title: "Rescues", group: "Puzzles", about: "Six rescue worlds with clear finish lines",
    render(body, data, act) {
      const run = data.run;
      if (!run) {
        data.list.forEach((r) => body.append(ft.card([
          ft.button(r.name.split(" ")[0], () => act("open", r.id), { key: "open-" + r.id, title: r.name }),
          ft.para(r.name),
          ft.para(r.done ? "Rescued ✓" : "Not rescued yet", "ft-note"),
        ], r.done ? "ft-done" : "")));
        return;
      }
      body.append(ft.heading(run.name), ft.para(run.story),
        ft.para("Goal: ecology " + run.goalEco + "% and stock " + run.goalStock + ", with at most " + run.slots + " buildings."),
        ft.para("Ecology " + run.eco + "% · Stock " + run.stock + " · Buildings " + run.used + " of " + run.slots + " · Cycles " + run.cycles),
        ft.meter(run.eco, 100, "Ecology"));
      run.parts.forEach((p, i) => body.append(ft.card([
        ft.para(p.name + " × " + p.built + " (" + (p.makes ? "+" + p.makes + " stock, " : "") + (p.eco > 0 ? "+" : "") + p.eco + " ecology each cycle)"),
        ft.button("Build (" + p.cost + ")", () => act("build", i), { key: "part-" + i, disabled: !p.can, title: "Build a " + p.name }),
      ])));
      body.append(ft.el("div", { class: "ft-row" }, [
        ft.button("Run", () => act("cycle"), { key: "cycle", title: "Run one cycle" }),
        ft.button("Retry", () => act("open", run.id), { key: "retry" }),
        ft.button("List", () => act("open", ""), { key: "list" }),
      ]));
      if (run.done) body.append(ft.para("Rescued ✓ This one is in the book.", "ft-text"));
    },
  });
})();

// R4-PS-25: mystery signals. R4-PS-27: orbit ratio sums.
(function () {
  "use strict";
  const ft = window.SolFt;

  ft.register({
    id: "signals", title: "Signals", group: "Puzzles", about: "Read three instruments and name the cause",
    render(body, data, act) {
      body.append(ft.para("Signals named: " + data.solved + " of " + data.total + "."),
        ft.el("ul", { class: "ft-log" }, data.causes.map((c) => ft.el("li", { text: c.name + ": " + c.hint + "." }))));
      data.signals.forEach((signal) => {
        const parts = [ft.heading(signal.name + (signal.done ? " ✓ " + signal.cause : ": odd readings"))];
        if (!signal.done) {
          signal.readings.forEach((r, i) => parts.push(r.text ? ft.para(r.instrument + ": " + r.text)
            : ft.button(r.instrument, () => act("check", signal.world + ":" + i), { key: "read-" + signal.world + i })));
          if (signal.readings.every((r) => r.text)) {
            parts.push(ft.el("div", { class: "ft-row", role: "group", "aria-label": "Name the cause" }, data.causes.map((c) =>
              ft.button(c.name, () => act("name", signal.world + ":" + c.id), { key: "name-" + signal.world + c.id }))));
          }
        }
        body.append(ft.card(parts, signal.done ? "ft-done" : ""));
      });
    },
  });

  let typed = "";
  ft.register({
    id: "sums", title: "Sums", group: "Puzzles", about: "Size a shipment with a quick ratio",
    render(body, data, act) {
      const input = ft.el("input", { type: "text", inputmode: "numeric", id: "ft-sum", "data-key": "sum", autocomplete: "off", value: typed });
      input.addEventListener("input", () => { typed = input.value; });
      const send = () => {
        const answer = input.value;
        typed = "";
        input.blur();
        act("answer", answer);
      };
      input.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); send(); } });
      body.append(ft.para(data.question), ft.el("label", { for: "ft-sum", text: "Your answer" }), input,
        ft.button("Send", send, { key: "send", title: "Send your answer" }),
        ft.para("Right answers bring " + data.bonus + " stock. Solved: " + data.solved + ", earned in all: " + data.earned + ".", "ft-note"));
    },
  });
})();

// R4-PS-23: the break-it lab.
(function () {
  "use strict";
  const ft = window.SolFt;

  ft.register({
    id: "breakit", title: "Breakage", group: "Puzzles", about: "After the finish: push toy numbers until they break",
    render(body, data, act) {
      if (!data.open) {
        body.append(ft.para("This lab opens once every world is terraformed. It uses toy numbers only, so your game is safe."));
        return;
      }
      body.append(ft.para("Toy numbers only. Your game is not touched."));
      Object.entries(data.toys).forEach(([toy, value]) => body.append(ft.card([
        ft.para(toy.charAt(0).toUpperCase() + toy.slice(1) + ": " + value),
        ft.el("div", { class: "ft-row" }, data.operations.filter((o) => o.toy === toy).map((o) =>
          ft.button(o.label, () => act("push", o.id), { key: "op-" + o.id, title: o.label + " " + toy }))),
      ])));
      body.append(ft.button("Mend", () => act("mend"), { key: "mend" }),
        ft.heading("Breakage log " + data.log.length + "/" + data.total),
        ft.el("ul", { class: "ft-log" }, data.log.map((line) => ft.el("li", { text: line }))));
    },
  });
})();
