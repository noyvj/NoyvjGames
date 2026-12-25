// Phone watering card: the watering and Review questions fill the screen, with the accent keys and large answer
// buttons at the bottom, in thumb reach.
(function () {
  "use strict";
  const PANELS = ["practice-panel", "review-panel"];
  const homes = {}; // panel id -> a placeholder marking where it was taken from

  // A fixed, full-screen panel has to be a child of <body> (an ancestor with a blur would trap it).
  function place(on) {
    PANELS.forEach((id) => {
      const panel = document.getElementById(id);
      if (!panel) return;
      if (on && panel.parentNode !== document.body) {
        homes[id] = document.createComment("champ-card:" + id);
        panel.before(homes[id]);
        document.body.appendChild(panel);
      } else if (!on && homes[id]) {
        if (panel.parentNode === document.body) homes[id].after(panel);
        homes[id].remove();
        delete homes[id];
      }
    });
  }

  window.ChampUI.ready(() => {
    window.ChampPhone.watch(place);
    // shared/mobile-dock.js moves the watering panel at its own breakpoint; settle the layout again after it.
    window.addEventListener("resize", () => setTimeout(() => place(window.ChampPhone.on), 0));
  });
})();
