// Phone layout: an optional tiny buzz when a purchase lands or a world finishes terraforming. Off by default.
(function () {
  "use strict";
  const ui = window.SolUI;
  const KEY = "sol-haptic";
  const BUY = '[id$="buy-generator-button"], [id$="buy-recycler-button"], [id$="buy-trade-route-button"], [id$="buy-sky-city-button"], .research-node-button';
  const supported = typeof navigator.vibrate === "function";
  const on = () => supported && ui.get(KEY, false) === true;
  const buzz = (pattern) => { if (on()) navigator.vibrate(pattern); };

  const built = () => {
    const data = ui.data();
    return data.worlds.reduce((sum, w) => sum + w.generators + w.recyclers + w.routes + w.skyCities, data.researched);
  };
  // Looked at before the game's own handler runs, and again right after: only a purchase that landed buzzes.
  document.addEventListener("click", (e) => {
    const button = e.target.closest && e.target.closest(BUY);
    if (!button || button.id.startsWith("sol-") || !on()) return;
    const before = built();
    setTimeout(() => { if (built() > before) buzz(15); }, 0);
  }, true);

  ui.ready.then(() => {
    ui.addSetting(KEY, "Buzz when a purchase lands or a world is finished", false, () => buzz(15),
      supported ? "" : "This browser can't vibrate, so nothing will happen here.");
    let last = null;
    setInterval(() => {
      if (!on()) { last = null; return; }
      const now = {};
      ui.data().worlds.forEach((w) => { now[w.key] = w.terraform; });
      // Only a world seen just short of finished counts, so loading a finished save does not buzz.
      if (last && Object.keys(now).some((k) => last[k] >= 95 && last[k] < 100 && now[k] >= 100)) buzz([60, 60, 60]);
      last = now;
    }, 1000);
  });
})();
