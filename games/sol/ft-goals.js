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
