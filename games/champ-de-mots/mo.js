// Phone layout tools (Classic page only). Marks <html> with "champ-phone" on a phone-sized screen (narrow, or a short
// touch screen held sideways) and loads the mo-*.js files; every rule in mo.css is scoped to that class.
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT === "pc") return;
  const query = window.matchMedia("(max-width: 640px), (max-height: 500px) and (pointer: coarse)");
  const listeners = [];
  const state = window.ChampPhone = {
    on: false,
    // fn(on) runs now and every time the layout changes.
    watch(fn) { listeners.push(fn); fn(state.on); },
  };
  function apply() {
    const on = query.matches;
    if (on === state.on) { if (on) listeners.forEach((fn) => fn(on)); return; }
    state.on = on;
    document.documentElement.classList.toggle("champ-phone", on);
    listeners.forEach((fn) => fn(on));
  }
  query.addEventListener("change", apply);
  window.addEventListener("orientationchange", () => setTimeout(apply, 200));
  apply();
  ["champ-ui.js", "mo-home.js", "mo-card.js", "mo-swipe.js", "mo-keys.js", "mo-tabs.js", "mo-five.js", "mo-games.js", "mo-offline.js", "mo-night.js"].forEach((src) => {
    const script = document.createElement("script");
    script.src = src;
    script.async = false; // keep this order
    document.body.appendChild(script);
  });
})();
