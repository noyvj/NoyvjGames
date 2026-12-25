// R4-SO-3: each world's signature building, on its own view and all together under More.
(function () {
  "use strict";
  const ft = window.SolFt;
  const ui = window.SolUI;
  const el = ft.el;

  function signatureCard(world, onBuild) {
    const parts = [el("p", { class: "ft-text" }, [el("strong", { text: world.name }), " (" + world.world + "). " + world.text])];
    if (world.built) parts.push(ft.para("Built ✓", "ft-note"));
    else if (!world.open) parts.push(ft.para("Open this world first.", "ft-note"));
    else parts.push(ft.button("Build (" + world.cost + " " + world.resource + ")", onBuild, { key: "sig-" + world.key, disabled: !world.can }));
    return ft.card(parts, world.built ? "ft-done" : "");
  }

  ft.register({
    id: "signatures", title: "Signatures", group: "Worlds", about: "One special building on every world",
    render(body, data, act) {
      data.worlds.forEach((world) => body.append(signatureCard(world, () => act("build", world.key))));
    },
  });

  ui.ready.then(() => {
    const boxes = {};
    const WORLDS = ["Earth", "Mars", "Moon", "Venus", "AsteroidBelt", "Pluto", "JupiterMoons", "SaturnMoons"];
    WORLDS.forEach((world) => {
      const reset = document.getElementById(ft.prefix(world) + "reset-world-button");
      if (!reset) return;
      boxes[world] = el("div", { class: "section ft-signature" });
      reset.parentNode.insertBefore(boxes[world], reset);
    });
    const last = {};
    ft.every(() => {
      ft.read("signatures").worlds.forEach((world) => {
        const json = JSON.stringify(world);
        if (!boxes[world.key] || last[world.key] === json) return;
        last[world.key] = json;
        boxes[world.key].replaceChildren(signatureCard(world, () => { ft.act("signatures", "build", world.key); }));
      });
    });
  });
})();

// R4-PS-29: the tidy base plots.
(function () {
  "use strict";
  const ft = window.SolFt;
  const LOOK = { ".": ["", "empty"], m: ["⛏️", "miner"], r: ["♻️", "Recycler"] };
  let at = "Earth";

  ft.register({
    id: "tidy", title: "Tidy", group: "Calm", about: "Arrange your buildings for a little neatness",
    render(body, data, act) {
      const world = data.worlds.find((w) => w.key === at) || data.worlds[0];
      if (!world) { body.append(ft.para("No world is open.")); return; }
      body.append(ft.el("div", { class: "ft-row", role: "group", "aria-label": "World" }, data.worlds.map((w) =>
        ft.button(ft.short(w.key, w.name), () => { at = w.key; ft.show("tidy"); }, { key: "tidy-" + w.key, pressed: w.key === world.key }))),
        ft.para("Tap a plot to change it. Put like beside like. Spare: " + world.spareMiners + " miners, " + world.spareRecyclers + " Recyclers."),
        ft.el("div", { class: "ft-plot", role: "group", "aria-label": world.name + " plot" }, world.grid.split("").map((kind, i) => {
          const cell = ft.button(LOOK[kind][0], () => act("tap", world.key + ":" + i), { key: "cell" + i });
          cell.setAttribute("aria-label", "Row " + (Math.floor(i / data.side) + 1) + " column " + (i % data.side + 1) + ": " + LOOK[kind][1]);
          return cell;
        })),
        ft.para("Neat: " + world.neat + " of " + world.pieces + ". Production bonus: +" + world.bonus + "% (needs " + data.min + " pieces, 5% at most)."),
        ft.button("Clear", () => act("clear", world.key), { key: "clear" }));
    },
  });
})();
