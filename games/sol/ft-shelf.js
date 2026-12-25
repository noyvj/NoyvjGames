// R4-PS-7: the number shelf.
(function () {
  "use strict";
  const ft = window.SolFt;

  ft.register({
    id: "shelf", title: "Numbers", group: "Collections", about: "A plaque for each huge size you reach",
    render(body, data) {
      body.append(ft.para(data.earned.length + " of " + data.total + " plaques. Gathered in all: " + Math.floor(data.gathered).toLocaleString("en-GB") + "."));
      if (data.next) body.append(ft.para("Next plaque: " + data.next.name + " (1 followed by " + data.next.power + " zeros)."),
        ft.meter(data.gathered, Math.pow(10, data.next.power), "Toward " + data.next.name));
      data.earned.forEach((p) => body.append(ft.card([ft.heading(p.name + " · 10^" + p.power), ft.para(p.note, "ft-note")], "ft-done ft-plaque")));
    },
  });
})();

// R4-PS-11: the sticker album.
(function () {
  "use strict";
  const ft = window.SolFt;
  const GLYPHS = { gen: "⛏️", rec: "♻️", sky: "🎈", route: "🚀", depot: "📦", relief: "🚑" };
  let page = 0;

  ft.register({
    id: "album", title: "Album", group: "Collections", about: "A sticker for everything you have built",
    render(body, data) {
      body.append(ft.para(data.found + " of " + data.total + " stickers (" + data.percent + "%)"), ft.meter(data.found, data.total, "Album filled"));
      const current = data.pages[page];
      const turn = (step) => { page = (page + step + data.pages.length) % data.pages.length; ft.show("album"); };
      body.append(ft.el("div", { class: "ft-row" }, [
        ft.button("Back", () => turn(-1), { key: "back" }),
        ft.el("strong", { text: current.name + " " + current.stickers.filter((s) => s.has).length + "/" + current.stickers.length }),
        ft.button("Next", () => turn(1), { key: "next" }),
      ]));
      body.append(ft.el("ul", { class: "ft-stickers" }, current.stickers.map((s) => ft.el("li", { class: s.has ? "ft-sticker" : "ft-sticker ft-blank" }, [
        ft.el("span", { "aria-hidden": "true", text: s.has ? GLYPHS[s.kind] : "○" }),
        ft.el("span", { text: s.text + (s.has ? "" : " (not yet)") }),
      ]))));
    },
  });
})();

// R4-PS-28: the recipe book.
(function () {
  "use strict";
  const ft = window.SolFt;

  ft.register({
    id: "recipes", title: "Recipes", group: "Collections", about: "Every conversion chain, with a tick when made",
    render(body, data, act) {
      body.append(ft.para("Chains made: " + data.made + " of " + data.total + "."));
      data.recipes.forEach((recipe) => {
        const rows = recipe.steps.map((s) => {
          const item = ft.el("li", { class: s.done ? "ft-node ft-node-has" : "ft-node" }, [
            ft.el("span", { text: (s.done ? "✓ " : "→ ") + s.product + " (" + s.amount + " " + s.resource + ", " + s.world + ")" }),
          ]);
          if (s.next) item.append(ft.button("Make", () => act("make", recipe.id), { key: "make-" + recipe.id, disabled: !s.can, title: "Make " + s.product }));
          return item;
        });
        body.append(ft.card([ft.heading(recipe.name + (recipe.made ? " ✓" : "")), ft.para(recipe.note, "ft-note"), ft.el("ul", { class: "ft-web" }, rows)],
          recipe.made ? "ft-done" : ""));
      });
    },
  });
})();
