// Loads the extra page scripts: the shared helper, then the Desktop tools (pc.html) or the phone views (index.html).
(function () {
  "use strict";
  const pc = window.NOYVJ_LAYOUT === "pc";
  const names = ["ui-common", "ft-core", "ft-why", "ft-hints", "ft-moments", "ft-trade", "ft-skins", "ft-tints", "ft-worlds", "ft-puzzles", "ft-openings", "ft-story", "ft-wonders", "ft-goals", "ft-window", "ft-coach", "ft-shelf", "ft-coop"].concat(!pc ? ["mo-carousel", "mo-sheet", "mo-pull", "mo-plan-swipe", "mo-place", "mo-haptic", "mo-calm", "mo-compact"] : ["pc-keys", "pc-docks", "pc-tools", "pc-palette", "pc-map", "pc-log", "pc-layouts", "pc-files"]);
  const styles = [pc ? "pc-extras.css" : "mo.css", "ft.css"];
  styles.forEach((href) => {
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = href;
    document.head.appendChild(link);
  });
  names.forEach((name) => {
    const script = document.createElement("script");
    script.src = name + ".js";
    script.async = false; // run in this order
    document.body.appendChild(script);
  });
})();
