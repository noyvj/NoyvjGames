// Phone layout: swipe a research card right (left to right only, so scrolling never triggers it) to put it on the
// Build Plan, with Undo. Each card also has a "+ Plan" button. Nothing is bought.
(function () {
  "use strict";
  const ui = window.SolUI;
  const { el, byId } = ui;
  const narrow = window.matchMedia("(max-width: 700px)");
  const NEEDED = 90;

  function add(card) {
    const text = "Research: " + card.querySelector(".research-node-name").textContent;
    if (ui.call("ui_plan_step", text)) {
      ui.toast("Added to the Build Plan", "Undo", () => ui.call("ui_plan_remove", text));
    } else {
      ui.toast("Already on the Build Plan, or the plan is full");
    }
  }

  let drag = null;
  const rest = () => {
    if (drag) { drag.card.style.transform = ""; drag.card.classList.remove("sol-swipe-ready"); }
    drag = null;
  };
  document.addEventListener("touchstart", (e) => {
    rest();
    if (!narrow.matches || e.touches.length !== 1 || ui.modalOpen() || e.target.closest("button")) return;
    const card = e.target.closest("#research-node-list .research-node:not(.research-node--researched)");
    const x = card && e.touches[0].clientX;
    if (card && x > 24) drag = { card, x, y: e.touches[0].clientY, dx: 0, locked: false };
  }, { passive: true });
  document.addEventListener("touchmove", (e) => {
    if (!drag) return;
    const dx = e.touches[0].clientX - drag.x;
    const dy = e.touches[0].clientY - drag.y;
    if (!drag.locked) {
      if (Math.hypot(dx, dy) < 12) return;
      if (dx <= 0 || dx < 2 * Math.abs(dy)) { rest(); return; } // a scroll, or the wrong way
      drag.locked = true;
    }
    drag.dx = Math.max(0, Math.min(dx, 140));
    drag.card.style.transform = "translateX(" + drag.dx + "px)";
    drag.card.classList.toggle("sol-swipe-ready", drag.dx >= NEEDED);
  }, { passive: true });
  document.addEventListener("touchend", () => {
    const hit = drag && drag.locked && drag.dx >= NEEDED ? drag.card : null;
    rest();
    if (hit) add(hit);
  }, { passive: true });
  document.addEventListener("touchcancel", rest);

  function decorate() {
    document.querySelectorAll("#research-node-list .research-node:not(.research-node--researched)").forEach((card) => {
      if (card.querySelector(".sol-plan-button")) return;
      const name = card.querySelector(".research-node-name").textContent;
      card.append(el("button", { type: "button", class: "sol-plan-button", text: "+ Plan", "aria-label": "Add " + name + " to the Build Plan",
        onclick: () => add(card) }));
    });
  }

  ui.ready.then(() => {
    decorate();
    new MutationObserver(decorate).observe(byId("research-node-list"), { childList: true });
  });
})();
