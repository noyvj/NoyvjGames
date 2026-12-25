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
          ft.button(r.name, () => act("open", r.id), { key: "open-" + r.id }),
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
