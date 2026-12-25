/* R4-PC-28: the forager's recipe book, handed on to you. Making something uses nothing up. */
(function () {
  "use strict";
  const grove = window.CanopyGrove;
  if (!grove) return;
  let message = "";
  grove.register({
    id: "recipes", order: 110, icon: "\uD83D\uDCD6", title: "Forager's book",
    render(body) {
      const el = grove.el;
      const state = grove.json("recipes_json");
      body.append(el("p", { text: "The old forager presses a worn book into your hands: \u201CThe forest gives, if you look. Make yourself at home.\u201D" }),
        el("p", { class: "species-note", text: "These are made-up game recipes. Never eat or drink wild plants or fungi because of a game." }));
      const list = el("ul", { class: "grove-list-plain" });
      state.recipes.forEach((recipe, i) => {
        list.append(el("li", null, el("strong", { text: recipe.name + " " }),
          recipe.made ? el("span", { text: "\u2014 made, ready for the cabin" })
            : recipe.missing.length ? el("span", { text: "\u2014 first " + recipe.missing.join(" and ") })
              : grove.button("Make it", () => { if (grove.call("recipe_make", recipe.name)) message = recipe.name + " made. Put it up in the cabin."; grove.refresh(); }, { id: "make-" + i })));
      });
      body.append(list, el("p", { role: "status", text: message }), el("p", { class: "grove-count", text: "Recipes made: " + state.made + " of " + state.total }));
    },
  });
})();
