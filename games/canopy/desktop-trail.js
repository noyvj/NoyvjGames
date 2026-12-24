/* R4-CAPC-10: a faint ring marks the grid cursor, and the plots the arrow keys crossed in the last minute keep
   a dot that fades with age, so the plots you keep missing stay plain. */
(function () {
  "use strict";
  const desk = window.CanopyDesk;
  if (!desk) return;
  const MINUTE = 60000, MOVES = ["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"];

  desk.setup(function () {
    let trail = [], cursor = null, pressed = 0, cols = desk.cols();

    function paint() {
      const now = Date.now();
      if (desk.cols() !== cols) { cols = desk.cols(); trail = []; cursor = null; }
      trail = trail.filter((step) => now - step.t < MINUTE);
      const age = new Map();
      trail.forEach((step) => age.set(step.i, now - step.t));
      [...desk.grid().children].forEach((tile, i) => {
        tile.querySelectorAll(":scope > .desk-ring, :scope > .desk-trail").forEach((n) => n.remove());
        if (i === cursor) tile.appendChild(desk.el("span", { class: "desk-ring", "aria-hidden": "true" }));
        else if (age.has(i)) {
          const a = age.get(i);
          tile.appendChild(desk.el("span", { class: "desk-trail desk-trail-" + (a < 10000 ? 1 : a < 30000 ? 2 : 3), "aria-hidden": "true" }));
        }
      });
    }

    window.addEventListener("keydown", (e) => {
      const key = window.CanopyKeys ? window.CanopyKeys.canonical(e) : e.key;
      if (MOVES.indexOf(key) !== -1) pressed = Date.now();
    }, true);
    desk.grid().addEventListener("focusin", (e) => {
      const i = desk.indexOf(e.target);
      if (i === null) return;
      /* Only arrow moves leave a trail; a redraw that puts the focus back adds nothing. */
      if (cursor !== null && cursor !== i && Date.now() - pressed < 300) trail.push({ i: cursor, t: Date.now() });
      if (cursor === i) return;
      cursor = i;
      paint();
    });
    desk.onRender(paint);
    desk.trail = () => trail.map((step) => step.i);
  });
})();
