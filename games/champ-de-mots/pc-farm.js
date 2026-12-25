// Desktop farm tools: walking the farm with the keyboard (arrows, Home, End; Tab moves on natively; Enter waters;
// number keys pick a choice; Enter again goes to the next plot).
(function () {
  "use strict";
  const api = window.ChampUI;
  let current = null; // plot id last focused

  const cells = () => [...document.querySelectorAll("#farm .plot")].filter((c) => !c.hidden && !c.disabled && c.getClientRects().length);

  function mark(id) {
    const old = document.querySelector("#farm .plot--current");
    if (old) old.classList.remove("plot--current");
    current = id;
    const cell = id && document.getElementById("plot-" + id);
    if (cell) cell.classList.add("plot--current");
  }

  function go(cell) {
    if (!cell) return;
    cell.focus({ preventScroll: true });
    cell.scrollIntoView({ block: "nearest", inline: "nearest" });
  }

  // Up and down: the nearest plot (sideways) among the closest line of plots above or below.
  function vertical(list, from, down) {
    const a = from.getBoundingClientRect();
    const middle = a.left + a.width / 2;
    let best = null, bestScore = Infinity;
    list.forEach((cell) => {
      const b = cell.getBoundingClientRect();
      const gap = down ? b.top - a.bottom : a.top - b.bottom;
      if (gap < -2) return;
      if (Math.abs(b.left - a.left) > 600) return;
      const score = gap * 4 + Math.abs(b.left + b.width / 2 - middle);
      if (score < bestScore) { best = cell; bestScore = score; }
    });
    return best;
  }

  function move(key) {
    const list = cells();
    if (!list.length) return false;
    const active = document.activeElement;
    let at = list.indexOf(active);
    if (at < 0) {
      // Nothing on the farm is focused yet: start where the player was, or at the first plot.
      go(list.find((c) => c.id === "plot-" + current) || list[0]);
      return true;
    }
    if (key === "ArrowLeft") go(list[Math.max(0, at - 1)]);
    else if (key === "ArrowRight") go(list[Math.min(list.length - 1, at + 1)]);
    else if (key === "ArrowUp" || key === "ArrowDown") go(vertical(list, active, key === "ArrowDown"));
    else {
      const row = active.parentElement;
      const mine = list.filter((c) => c.parentElement === row);
      go(key === "Home" ? mine[0] : mine[mine.length - 1]);
    }
    return true;
  }

  const questionOpen = () => {
    const panel = document.getElementById("practice-panel");
    return panel && !panel.hidden;
  };

  document.addEventListener("focusin", (e) => { const id = api.plotId(e.target); if (id) mark(id); });
  document.addEventListener("click", (e) => { const id = api.plotId(e.target); if (id) mark(id); });

  document.addEventListener("keydown", (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey || e.defaultPrevented) return;
    if (questionOpen()) {
      const next = document.getElementById("practice-next-button");
      if (e.key === "Enter" && e.target.id === "practice-answer-input" && next && !next.hidden) {
        e.preventDefault(); e.stopPropagation(); next.click(); return;
      }
      if (/^[1-9]$/.test(e.key) && !/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) {
        const choice = document.getElementById("practice-choice-" + (Number(e.key) - 1));
        if (choice && !choice.disabled) { e.preventDefault(); choice.click(); }
      }
      return;
    }
    if (!["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "Home", "End"].includes(e.key)) return;
    const onPlot = !!api.plotId(document.activeElement);
    const idle = !document.activeElement || document.activeElement === document.body || document.activeElement.id === "water-next-button";
    if (!onPlot && !(idle && e.key.startsWith("Arrow"))) return;
    if (api.blocked()) return;
    if (move(e.key)) e.preventDefault();
  }, true);

  // A redraw rewrites each cell's classes, so put the ring back.
  api.onRender(() => mark(current));
})();
