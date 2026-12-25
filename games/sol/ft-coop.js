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
