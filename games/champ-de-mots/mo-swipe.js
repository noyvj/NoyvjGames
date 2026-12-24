// Phone gesture: swipe from a plot to the right to water it. Tapping the plot still does the same.
(function () {
  "use strict";
  const DISTANCE = 48;
  let start = null, swallow = 0;

  window.ChampUI.ready(() => {
    const farm = document.getElementById("farm");
    const drop = window.ChampUI.el("span", "champ-drop", "💧");
    drop.setAttribute("aria-hidden", "true");
    drop.hidden = true;
    document.body.appendChild(drop);
    const stop = () => { if (start) start.cell.classList.remove("champ-swiping"); start = null; drop.hidden = true; };

    farm.addEventListener("pointerdown", (e) => {
      const cell = e.target.closest(".plot");
      if (!window.ChampPhone.on || !cell || cell.disabled || e.pointerType === "mouse") return;
      start = { x: e.clientX, y: e.clientY, cell, id: e.pointerId };
    });
    farm.addEventListener("pointermove", (e) => {
      if (!start || e.pointerId !== start.id) return;
      const dx = e.clientX - start.x, dy = Math.abs(e.clientY - start.y);
      if (dy > 40) { stop(); return; }
      if (dx > 12) {
        start.cell.classList.add("champ-swiping");
        drop.hidden = false;
        drop.style.left = e.clientX + "px";
        drop.style.top = e.clientY - 34 + "px";
        drop.classList.toggle("champ-drop--ready", dx >= DISTANCE);
      }
    });
    farm.addEventListener("pointerup", (e) => {
      if (!start || e.pointerId !== start.id) return;
      const dx = e.clientX - start.x, dy = Math.abs(e.clientY - start.y), cell = start.cell;
      stop();
      if (dx >= DISTANCE && dy <= dx / 2) {
        swallow = e.timeStamp + 500; // the tap that may follow the swipe must not open a second question
        window.ChampUI.py("desk_water", cell.id.slice(5));
      }
    });
    farm.addEventListener("pointercancel", stop);
    farm.addEventListener("click", (e) => { if (e.timeStamp < swallow) { e.stopPropagation(); e.preventDefault(); swallow = 0; } }, true);
  });
})();
