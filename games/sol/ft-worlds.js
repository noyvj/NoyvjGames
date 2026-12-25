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
