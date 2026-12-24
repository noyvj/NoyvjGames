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

  V.onUpdate(start);
})();
