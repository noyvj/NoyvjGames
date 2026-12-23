// GH-7: the "Today's run" button (shared/seed.js) above the puzzle bar. It hands Python the UTC date; loop_daily.py works
// the scenario out from that date and keeps the personal bests. A finished day is marked for the hub's Today strip.
(function () {
  "use strict";
  window.LoopDaily = {
    mount(pyodide) {
      const opener = document.getElementById("levels-open-button");
      const seed = window.NoyvjSeed;
      if (!opener || !seed || !seed.daily || document.getElementById("daily-slot")) return;
      const slot = document.createElement("div");
      slot.id = "daily-slot";
      opener.before(slot);
      seed.daily.mountButton(slot, {
        game: "loop",
        hideStreak: true,
        onStart: (_seed, info) => {
          pyodide.globals.get("on_daily_start")(info.date);
          const bar = document.getElementById("puzzle-bar");
          if (bar && !bar.hidden) bar.scrollIntoView({ block: "nearest" });
        },
      });
    },
  };
  window.loopDailyDone = function (date, score, text) {
    const seed = window.NoyvjSeed;
    if (seed && seed.daily && seed.daily.today() === date) seed.daily.markCompleted("loop", { score, text });
  };
})();
