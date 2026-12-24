/* Aftermath, narrow Classic page only (does nothing on the Desktop page). Built on view-common.js. A swipe, drag,
   double-tap or long press here only looks or asks: nothing is spent without a tap on a button, and each gesture
   has a button or key that does the same. */
(function () {
  "use strict";
  const V = window.AftermathViews;
  if (!V || V.desktop) return;
  const media = window.matchMedia("(max-width: 640px)");
  const parts = []; // each: { build(state) once, update(state) every redraw, leave() when the screen widens }
  let built = false;

  function start(state) {
    if (!media.matches) {
      if (built) parts.forEach(function (p) { if (p.leave) p.leave(); });
      return;
    }
    if (!built) {
      built = true;
      parts.forEach(function (p) { if (p.build) p.build(state); });
    }
    parts.forEach(function (p) { if (p.update) p.update(state); });
  }

  function onNarrow() { return media.matches; }
  function onChange() { if (V.state()) start(V.state()); }
  if (media.addEventListener) media.addEventListener("change", onChange);
  else media.addListener(onChange);

  // ---- R4-AFMO-9: a thin strip at the top with knowledge and resilience, kept while scrolling ------------
  let strip = null;
  parts.push({
    build: function () {
      strip = V.el("div");
      strip.id = "view-strip";
      strip.setAttribute("role", "group");
      strip.setAttribute("aria-label", "Your main numbers");
      ["knowledge", "resilience", "resources"].forEach(function (name) { strip.appendChild(V.el("span", "view-strip-" + name)); });
      document.body.appendChild(strip);
    },
    update: function (state) {
      strip.children[0].textContent = "\uD83E\uDDE0 " + state.knowledge + " knowledge";
      strip.children[1].textContent = "\uD83D\uDEE1\uFE0F " + state.run.resilience + " resilience (" + state.run.mitigation + "%)";
      strip.children[2].textContent = "\uD83D\uDCE6 " + state.run.resources;
    },
  });

  // The phone-only cards sit in one column above the game's own panels: home card, then the coming disaster.
  let top = null;
  function topStack() {
    if (!top) {
      top = V.el("div");
      top.id = "view-top";
      const game = V.byId("game");
      const after = game.querySelector(".game-toolbar");
      game.insertBefore(top, after ? after.nextSibling : game.firstChild);
    }
    return top;
  }

  function skillById(id) {
    const state = V.state();
    return state && state.skills.find(function (s) { return s.id === id; });
  }

  // ---- R4-AFMO-4: the home card: resilience level, knowledge and the next skill you can reach -----------
  let home = null;
  let homeSkill = null;
  parts.push({
    build: function () {
      home = V.el("section");
      home.id = "view-home";
      home.setAttribute("aria-label", "Your tree at a glance");
      home.appendChild(V.el("p", "view-home-level"));
      home.appendChild(V.el("p", "view-home-knowledge"));
      home.appendChild(V.button("secondary view-home-next", "", function () { if (homeSkill) V.showSkill(homeSkill); }));
      topStack().appendChild(home);
    },
    update: function (state) {
      const owned = state.skills.filter(function (s) { return s.owned; }).length;
      home.children[0].textContent = "Resilience level " + owned + " of " + state.skills.length + " skills \u00B7 this run "
        + state.run.resilience + " resilience (" + state.run.mitigation + "% less damage)";
      home.children[1].textContent = "Knowledge " + state.knowledge + " to spend \u00B7 " + state.lifetime_knowledge + " earned in all";
      const next = state.next_skill;
      homeSkill = next && next.id;
      home.children[2].textContent = !next ? "Every skill is yours."
        : "Next: " + next.label + " (" + next.cost + ")" + (next.available ? ", ready to unlock" : ", " + next.short + " more knowledge");
      home.children[2].disabled = !next;
    },
  });

  V.onUpdate(start);
})();
