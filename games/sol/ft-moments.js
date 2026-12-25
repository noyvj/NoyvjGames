// R4-SO-5: pause the game when research finishes a level, a world is completed, or ecology drops under 15%.
(function () {
  "use strict";
  const ft = window.SolFt;
  const ui = window.SolUI;
  const KEY = "sol-auto-pause";
  const LEVELS = { near_bodies: "Near Bodies research is finished", far_bodies: "Far Bodies research is finished" };
  let before = null;
  let loads = -1;

  function snapshot() {
    const data = ui.data();
    return {
      levels: data.research.filter((n) => LEVELS[n.id] && n.status === "researched").map((n) => n.id),
      done: data.worlds.filter((w) => w.terraform >= 100).map((w) => w.key),
      low: data.worlds.filter((w) => w.unlocked && w.ecology < 15).map((w) => w.key),
      names: Object.fromEntries(data.worlds.map((w) => [w.key, w.name])),
    };
  }

  function check() {
    const now = snapshot();
    const count = ui.call("ui_load_count");
    if (count !== loads) { loads = count; before = null; } // a loaded save is not a "moment"
    const fresh = (list, old) => list.filter((item) => !old.includes(item));
    let reason = "";
    if (before) {
      const level = fresh(now.levels, before.levels)[0];
      const done = fresh(now.done, before.done)[0];
      const low = fresh(now.low, before.low)[0];
      if (level) reason = LEVELS[level];
      else if (done) reason = now.names[done] + " is fully terraformed";
      else if (low) reason = "Ecology on " + now.names[low] + " is under 15%";
    }
    before = now;
    if (!reason || !ui.get(KEY, false)) return;
    const time = window.NoyvjTime && window.NoyvjTime.get("sol");
    if (!time || time.paused) return;
    time.pause();
    ui.toast("Paused: " + reason + ".", "Resume", () => time.resume());
  }

  ui.ready.then(() => {
    ui.addSetting(KEY, "Auto-pause on important moments (research finished, world completed, ecology under 15%)", false, () => {});
    ft.every(check);
    check();
  });
})();
