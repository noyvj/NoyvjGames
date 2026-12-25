// Phone layout: compact numbers. Bigger digits, with the unit on a second line (4.2 over "million").
(function () {
  "use strict";
  const ui = window.SolUI;
  const KEY = "sol-compact";
  const apply = (on) => {
    if (on) document.documentElement.dataset.compact = "on";
    else delete document.documentElement.dataset.compact;
    ui.call("ui_set_compact", on);
  };
  ui.ready.then(() => {
    ui.addSetting(KEY, "Compact numbers (big digits, the unit on a second line)", false, apply);
    if (ui.get(KEY, false)) apply(true);
  });
})();
