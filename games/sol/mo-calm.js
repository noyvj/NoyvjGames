// Phone layout: battery-saver calm mode. No animation, numbers redraw once a second, a dark flat theme. The game
// itself keeps running at its normal pace.
(function () {
  "use strict";
  const ui = window.SolUI;
  const KEY = "sol-calm";
  const root = document.documentElement;
  let themeBefore = null;

  function apply(on) {
    ui.call("ui_set_calm", on);
    if (on) {
      if (root.dataset.calm !== "on") themeBefore = root.getAttribute("data-theme");
      root.dataset.calm = "on";
      root.setAttribute("data-theme", "dark");
    } else if (root.dataset.calm === "on") {
      delete root.dataset.calm;
      if (themeBefore === null) root.removeAttribute("data-theme");
      else root.setAttribute("data-theme", themeBefore);
    }
  }

  ui.ready.then(() => {
    ui.addSetting(KEY, "Battery-saver calm mode (no animation, numbers once a second, dark flat screen)", false, apply);
    if (ui.get(KEY, false)) apply(true);
  });
})();
