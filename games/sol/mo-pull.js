// Phone layout: pull down from the top of the page to open the Governor Report (the toolbar button does the same).
// It only opens a view.
(function () {
  "use strict";
  const ui = window.SolUI;
  const { el, byId } = ui;
  const narrow = window.matchMedia("(max-width: 700px)");
  const NEEDED = 100;
  const hint = el("div", { id: "sol-pull-hint", "aria-hidden": "true" });
  hint.hidden = true;
  let from = null;
  let ready = false;

  const atTop = () => (window.scrollY || document.documentElement.scrollTop) <= 0;
  const reset = () => { from = null; ready = false; hint.hidden = true; };

  document.addEventListener("touchstart", (e) => {
    reset();
    if (!narrow.matches || e.touches.length !== 1 || !atTop() || ui.modalOpen()) return;
    // Lists that scroll on their own keep their own swipe.
    if (e.target.closest("#save-widget, .sol-sheet, .sol-modal, textarea, input, .cross-summary-group")) return;
    from = [e.touches[0].clientX, e.touches[0].clientY];
  }, { passive: true });
  document.addEventListener("touchmove", (e) => {
    if (!from) return;
    const dx = e.touches[0].clientX - from[0];
    const dy = e.touches[0].clientY - from[1];
    if (!atTop() || dy < 0 || Math.abs(dx) > Math.max(30, dy / 2)) { reset(); return; }
    ready = dy >= NEEDED;
    hint.hidden = dy < 30;
    hint.textContent = ready ? "Release to open the Governor Report" : "↓ Pull for the Governor Report";
  }, { passive: true });
  document.addEventListener("touchend", () => {
    const open = ready;
    reset();
    if (!open) return;
    ui.openPanel("governor-report-toggle-button", "governor-report-panel");
    byId("governor-report-panel").scrollIntoView({ block: "center" });
  }, { passive: true });
  document.addEventListener("touchcancel", reset);

  ui.ready.then(() => document.body.append(hint));
})();
