// R4-PS-19: the two-player split. The whole shared game travels in the invite link; nothing goes to a server.
(function () {
  "use strict";
  const ft = window.SolFt;
  const ui = window.SolUI;
  let mine = ""; // "0" Miner, "1" Keeper, "" both seats on this screen
  let pasted = "";

  const linkFor = (code) => location.origin + location.pathname + "#coop=" + code;

  ft.register({
    id: "coop", title: "Partner", group: "Stories", about: "Share a small system with a friend by link",
    render(body, data, act) {
      body.append(ft.para("Goal: " + data.goalStock + " stock between you, with every world at " + data.goalEcology + "% ecology or better."),
        ft.para("Turn " + data.turn + ": the " + data.roles[data.role] + " to move, " + data.left + " actions left. Stock " + data.total + "." + (data.best ? " Best: " + data.best + " turns." : "")),
        ft.el("div", { class: "ft-row", role: "group", "aria-label": "Your seat" }, [["", "Both"], ["0", "Miner"], ["1", "Keeper"]].map(([v, label]) =>
          ft.button(label, () => { mine = v; ft.show("coop"); }, { key: "seat" + v, pressed: mine === v }))));
      const waiting = mine !== "" && Number(mine) !== data.role;
      data.worlds.forEach((w, i) => {
        const buttons = [ft.button(data.role === 0 ? "Miner" : "Recycler", () => act("build", i), {
          key: "build" + i, disabled: waiting || data.won || !data.left, title: "Build here for " + data.price })];
        if (w.owner === data.role) buttons.push(ft.button("Send", () => act("ship", i), {
          key: "ship" + i, disabled: waiting || data.won || !data.left || w.stock < data.ship, title: "Send " + data.ship + " to your partner" }));
        body.append(ft.card([ft.heading(w.name + " · " + data.roles[w.owner] + "'s world"),
          ft.para("Stock " + w.stock + " · Ecology " + w.ecology + "% · Miners " + w.miners + " · Recyclers " + w.recyclers),
          ft.el("div", { class: "ft-row" }, buttons)]));
      });
      if (data.won) body.append(ft.para("Balanced. Well played, both of you. ★"));
      body.append(ft.el("div", { class: "ft-row" }, [
        ft.button("Pass", () => act("end"), { key: "end", disabled: waiting || data.won, title: "End the turn and run one cycle" }),
        ft.button("Invite", () => {
          const link = linkFor(data.code);
          if (navigator.clipboard) navigator.clipboard.writeText(link).then(() => ui.toast("Link copied."), () => {});
        }, { key: "invite", title: "Copy the invite link" }),
        ft.button("New", () => act("new"), { key: "new" }),
      ]));
      const input = ft.el("input", { type: "text", id: "ft-coop-link", "data-key": "ft-coop-link", autocomplete: "off", value: pasted });
      input.addEventListener("input", () => { pasted = input.value; });
      body.append(ft.para(linkFor(data.code), "ft-code"), ft.el("label", { for: "ft-coop-link", text: "A link from your partner" }), input,
        ft.button("Join", () => { input.blur(); act("join", input.value); pasted = ""; }, { key: "join" }));
    },
  });

  // Arriving by an invite link: offer the shared game once the page is ready.
  ui.ready.then(() => {
    const match = /[#&]coop=([A-Za-z0-9._]+)/.exec(location.hash);
    if (!match) return;
    const choice = window.NoyvjOpeningScreen ? window.NoyvjOpeningScreen.choice : Promise.resolve("continue");
    choice.then(() => {
      ft.show("coop");
      ft.act("coop", "join", match[1]);
      history.replaceState(null, "", location.pathname + location.search);
    });
  });
})();

// R4-PS-22: Other Stars.
(function () {
  "use strict";
  const ft = window.SolFt;
  const ui = window.SolUI;
  let name = "";

  ft.register({
    id: "stars", title: "Stars", group: "Puzzles", about: "Grow a made-up system from a short name",
    render(body, data, act) {
      const run = data.run;
      if (!run) {
        const input = ft.el("input", { type: "text", id: "ft-star-name", "data-key": "ft-star-name", maxlength: "12", autocomplete: "off", value: name });
        input.addEventListener("input", () => { name = input.value; });
        const go = (seed) => { input.blur(); act("start", seed); };
        input.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); go(input.value); } });
        body.append(ft.para("The same name always gives the same eight worlds. Share the name with a friend."),
          ft.el("label", { for: "ft-star-name", text: "Seed name" }), input, ft.button("Chart", () => go(input.value), { key: "chart", title: "Chart this system" }));
        data.best.forEach((b) => body.append(ft.card([ft.para(b.seed + ": " + b.cycles + " cycles"),
          ft.button("Replay", () => go(b.seed), { key: "replay-" + b.seed })], "ft-done")));
        return;
      }
      body.append(ft.heading("System " + run.seed),
        ft.para("Green worlds " + run.green + " of " + run.total + " · Cycle " + run.cycles + " · Stock " + run.stock),
        ft.para("Terraforming rises while ecology is 70% or better and a Recycler is running. A world at half opens the next. Salvage brings 5 stock each cycle.", "ft-note"),
        ft.el("div", { class: "ft-row" }, [
          ft.button("Run", () => act("run", "1"), { key: "run", disabled: run.done, title: "Run one cycle" }),
          ft.button("Five", () => act("run", "5"), { key: "five", disabled: run.done, title: "Run five cycles" }),
          ft.button("Leave", () => act("leave"), { key: "leave", title: "Back to the seed list" }),
          ft.button("Share", () => {
            if (navigator.clipboard) navigator.clipboard.writeText(run.seed).then(() => ui.toast("Seed name copied."), () => {});
          }, { key: "share", title: "Copy the seed name" }),
        ]));
      if (run.done) body.append(ft.para("Every world is green. ★"));
      run.worlds.forEach((w, i) => body.append(ft.card([
        ft.heading(w.name + " · " + w.kind + " world"),
        ft.para("Ecology " + w.ecology + "% · Terraformed " + w.terraform + "% · Miners " + w.miners + " (+" + w.output + ") · Recyclers " + w.recyclers + " (+" + w.heal + ")"),
        ft.el("div", { class: "ft-row" }, [
          ft.button("Miner " + w.miner_cost, () => act("build", i + ":miner"), { key: "m" + i, disabled: !w.canMiner || run.done }),
          ft.button("Recycler " + w.recycler_cost, () => act("build", i + ":recycler"), { key: "r" + i, disabled: !w.canRecycler || run.done }),
        ]),
      ], w.terraform >= 100 ? "ft-done" : "")));
    },
  });
})();
