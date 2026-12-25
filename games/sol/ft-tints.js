// R4-PS-15: a colour for every resource, with lighter tints on a dark screen, and a page saying why.
// Every resource is still written by name, so a colour is never the only clue.
(function () {
  "use strict";
  const ft = window.SolFt;
  const ui = window.SolUI;
  const el = ft.el;
  const KEY = "sol-tints";
  const TINTS = [
    ["Earth", "Iron", "rust orange, the colour iron turns in air"],
    ["Mars", "Water Ice", "pale blue, like ice in shadow"],
    ["Moon", "Regolith", "warm grey, the colour of the dust"],
    ["Venus", "Sulfur", "yellow, sulfur's own colour"],
    ["AsteroidBelt", "Platinum", "cool silver, for a silver-white metal"],
    ["Pluto", "Tholins", "dusty pink, like the red-brown stains on Pluto"],
    ["JupiterMoons", "Helium-3", "lavender, after the glow of helium in a lamp tube"],
    ["SaturnMoons", "Methane", "mint, chosen to stand apart from the other seven"],
  ];

  function apply(on) {
    if (on) document.documentElement.dataset.tints = "on";
    else delete document.documentElement.dataset.tints;
  }

  ft.register({
    id: "colours", title: "Colours", group: "Looks", about: "What each resource colour means, and why",
    data: () => ({ on: ui.get(KEY, false) }),
    render(body, data) {
      body.append(ft.para("On a dark screen each resource uses a light tint, so the word stays easy to read. On a light screen the same hue is darkened. The name is always written too."));
      TINTS.forEach(([world, resource, why]) => {
        body.append(el("p", { class: "ft-text" }, [el("span", { class: "ft-swatch ft-tint-" + world, "aria-hidden": "true" }),
          el("strong", { class: "ft-tint-text ft-tint-" + world, text: resource }), ": " + why + "."]));
      });
      body.append(ft.button(data.on ? "Untint" : "Tint", () => {
        ui.set(KEY, !data.on);
        apply(!data.on);
        const box = document.getElementById(KEY + "-checkbox");
        if (box) box.checked = !data.on;
        ft.show("colours");
      }, { key: "tint", pressed: data.on }));
    },
  });

  ui.ready.then(() => {
    TINTS.forEach(([world]) => {
      const view = document.getElementById(ft.viewId(world));
      if (view) view.querySelectorAll(".resource-label, .resource-count").forEach((n) => n.classList.add("ft-tint-text", "ft-tint-" + world));
    });
    ui.addSetting(KEY, "Resource colour tints", false, apply);
    apply(ui.get(KEY, false));
  });
})();
