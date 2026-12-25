// R4-PS-3: the three play styles.
(function () {
  "use strict";
  const ft = window.SolFt;

  ft.register({
    id: "styles", title: "Styles", group: "Goals", about: "Three ways to finish, each with a badge",
    render(body, data) {
      data.styles.forEach((style) => {
        const done = style.goals.filter((g) => g.done).length;
        body.append(ft.heading(style.name + " " + done + "/" + style.goals.length + (style.earned ? " · Badge: " + style.badge + " ★" : "")));
        style.goals.forEach((g) => body.append(ft.card([
          ft.para((g.done ? "✓ " : "○ ") + g.text + (g.done ? "" : " (" + g.have + " of " + g.need + ")")),
        ], g.done ? "ft-done" : "")));
      });
    },
  });
})();

// R4-PS-12: the Mastery web.
(function () {
  "use strict";
  const ft = window.SolFt;
  let armed = "";

  ft.register({
    id: "mastery", title: "Mastery", group: "Goals", about: "A web of small lasting skills. No resets, no refunds",
    render(body, data, act) {
      body.append(ft.para("Points to spend: " + data.points + ". Learned " + data.used + " of " + data.total + "."),
        ft.para("A point comes from each achievement and each new world. Choices are permanent.", "ft-note"));
      data.branches.forEach((branch) => {
        const rows = branch.nodes.map((node, i) => {
          const has = i < branch.taken;
          const next = i === branch.taken;
          const item = ft.el("li", { class: has ? "ft-node ft-node-has" : "ft-node" }, [ft.el("span", { text: (has ? "★ " : "○ ") + node.name })]);
          if (next) {
            // Two taps, since there is no refund.
            item.append(ft.button(armed === node.id ? "Sure?" : "Learn", () => {
              if (armed !== node.id) { armed = node.id; ft.show("mastery"); return; }
              armed = "";
              act("take", node.id);
            }, { key: "take-" + branch.id, disabled: data.points < 1, title: "Learn " + node.name + " for one point" }));
          }
          return item;
        });
        body.append(ft.card([ft.heading(branch.name + " " + branch.taken + "/" + branch.nodes.length), ft.para(branch.effect + " for each node.", "ft-note"),
          ft.el("ul", { class: "ft-web" }, rows)]));
      });
    },
  });
})();
