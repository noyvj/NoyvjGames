/* R4-CA-6: the paint tool. Pick Clear, Replant or Adopt, then drag across plots with a mouse or pen, or tap or press
   Enter on plots one at a time. On touch screens a drag never paints (FY-D9: a swipe must not clear a forest). */
(function () {
  "use strict";
  const panel = document.getElementById("action-panel");
  const grid = document.getElementById("plot-grid");
  if (!panel || !grid || document.getElementById("paint-bar")) return;

  let tool = null;
  let dragging = false;
  let last = null;
  let painted = 0;

  const bar = document.createElement("div");
  bar.id = "paint-bar";
  bar.className = "paint-bar";
  bar.setAttribute("role", "group");
  bar.setAttribute("aria-label", "Paint tool");
  const label = document.createElement("span");
  label.textContent = "Paint:";
  bar.appendChild(label);
  const note = document.createElement("p");
  note.id = "paint-note";
  note.className = "tend-status";
  note.setAttribute("aria-live", "polite");
  const buttons = [["", "Off"], ["clear", "Clear"], ["replant", "Replant"], ["adopt", "Adopt"]].map(([kind, text]) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "secondary paint-button";
    button.id = "paint-" + (kind || "off");
    button.textContent = text;
    button.setAttribute("aria-pressed", String(!kind));
    button.addEventListener("click", () => choose(kind || null));
    bar.appendChild(button);
    return button;
  });
  panel.append(bar, note);

  function choose(kind) {
    tool = kind;
    painted = 0;
    buttons.forEach((b) => b.setAttribute("aria-pressed", String(b.id === "paint-" + (kind || "off"))));
    grid.classList.toggle("plot-grid--painting", !!kind);
    bar.classList.toggle("paint-bar--on", !!kind); // a phone's folded dock keeps an active tool in view
    note.textContent = kind ? "Drag across plots with a mouse, or tap or press Enter on each one. Esc turns it off." : "";
  }

  function indexOf(node) {
    const tile = node && node.closest ? node.closest("#plot-grid .plot-tile") : null;
    const match = tile && /^plot-(\d+)$/.exec(tile.id);
    return match ? Number(match[1]) : null;
  }

  function paint(index) {
    const fn = window.pyodide && window.pyodide.globals.get("paint_plot");
    if (!fn) return;
    if (fn(tool, index)) painted += 1;
    fn.destroy();
    note.textContent = painted + " plot" + (painted === 1 ? "" : "s") + " painted with " + tool + ". Undo takes back the last one.";
  }

  grid.addEventListener("pointerdown", (event) => {
    if (!tool || event.pointerType === "touch" || event.button !== 0) return;
    const index = indexOf(event.target);
    if (index === null) return;
    event.stopPropagation();
    event.preventDefault();
    dragging = true;
    last = index;
    paint(index);
  }, true);
  window.addEventListener("pointermove", (event) => {
    if (!dragging) return;
    const index = indexOf(document.elementFromPoint(event.clientX, event.clientY));
    if (index === null || index === last) return;
    last = index;
    paint(index);
  });
  const stop = () => { dragging = false; };
  window.addEventListener("pointerup", stop);
  window.addEventListener("pointercancel", stop);
  /* A tap or Enter paints; a mouse click was already painted on the way down. */
  grid.addEventListener("click", (event) => {
    if (!tool) return;
    const index = indexOf(event.target);
    if (index === null) return;
    event.stopPropagation();
    event.preventDefault();
    if (event.detail === 0 || event.pointerType === "touch" || last !== index) paint(index);
    last = null;
  }, true);
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && tool) choose(null);
  });
})();
