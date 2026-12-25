// R4-SO-1: the "Why" view, and a "Why?" button under each world's resource count.
(function () {
  "use strict";
  const ft = window.SolFt;
  const ui = window.SolUI;

  ft.register({
    id: "why", title: "Why", group: "Help", about: "The one thing holding each world back",
    render(body, data) {
      data.worlds.forEach((world) => {
        body.append(ft.card([
          ft.heading(world.name),
          ft.para(world.text),
          ft.para("Fix: " + world.fix, "ft-note"),
          ft.button("Fix", () => ft.goTo(world.go, world.selector), { key: "fix-" + world.key, title: world.fix }),
        ]));
      });
    },
  });

  ui.ready.then(() => {
    document.querySelectorAll('#game > [id$="-view"]').forEach((view) => {
      const count = view.querySelector(".resource-count");
      if (!count) return;
      const why = ft.el("button", { type: "button", class: "secondary ft-why", text: "Why?", "aria-label": "Why is this world slow?" });
      const line = ft.el("p", { class: "ft-why-line", role: "status", hidden: "" });
      why.addEventListener("click", () => {
        const data = ft.read("why");
        const world = data.worlds.find((w) => w.key === data.current);
        if (!world) return;
        if (!line.hidden) { line.hidden = true; return; }
        line.replaceChildren(world.text + " " + world.fix + " ",
          ft.el("button", { type: "button", class: "secondary ft-why", text: "Fix", onclick: () => { line.hidden = true; ft.goTo(world.go, world.selector); } }));
        line.hidden = false;
      });
      count.after(why, line);
    });
  });
})();
