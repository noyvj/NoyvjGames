/* R4-DRPC-4: the Round Ledger, Region Collection and Long-Horizon Outcomes windows can be resized and tiled side
   by side, and the arrangement is remembered in this browser. Drag the corner, or focus it and use the arrow
   keys (Shift plus arrows moves the window). */
(function () {
  "use strict";
  const desk = window.DriftDesk;
  if (!desk) return;
  const WINDOWS = [
    ["ledger-panel", "ledger-toggle-button"],
    ["collection-panel", "collection-toggle-button"],
    ["coda-section", "coda-button"],
  ];
  const KEY = "drift-desk-windows-v1", GAP = 8, MIN_W = 280, MIN_H = 200;

  let saved = {};
  try { saved = JSON.parse(localStorage.getItem(KEY) || "{}") || {}; } catch (e) { saved = {}; }
  const keep = () => { try { localStorage.setItem(KEY, JSON.stringify(saved)); } catch (e) { /* convenience only */ } };

  const frameOf = (id) => {
    const panel = document.getElementById(id);
    return panel && panel.closest(".pc-window-frame");
  };

  function apply(id) {
    const frame = frameOf(id), box = saved[id];
    if (!frame || !box || ![box.left, box.top, box.width, box.height].every(Number.isFinite)) return;
    const width = Math.max(MIN_W, Math.min(window.innerWidth, box.width));
    const height = Math.max(MIN_H, Math.min(window.innerHeight, box.height));
    frame.classList.add("pc-window-moved", "desk-sized");
    Object.assign(frame.style, {
      width: width + "px", height: height + "px", maxHeight: "none",
      left: Math.max(0, Math.min(window.innerWidth - width, box.left)) + "px",
      top: Math.max(0, Math.min(window.innerHeight - 56, box.top)) + "px",
    });
    lower();
  }
  /* The shell puts its dimming layer just under the newest window, which would leave the other tiled ones
     behind it and out of reach. While every open window is a sized one, the layer goes under them all. */
  function lower() {
    const backdrop = document.getElementById("pc-backdrop");
    const open = [...document.querySelectorAll(".pc-window-frame:not([hidden])")];
    if (backdrop && open.length && open.every((f) => f.classList.contains("desk-sized")) && backdrop.style.zIndex !== "899") backdrop.style.zIndex = "899";
  }
  function remember(id) {
    const r = frameOf(id).getBoundingClientRect();
    saved[id] = { left: Math.round(r.left), top: Math.round(r.top), width: Math.round(r.width), height: Math.round(r.height) };
    keep();
  }
  function forget() {
    saved = {};
    keep();
    WINDOWS.forEach(([id]) => {
      const frame = frameOf(id);
      if (!frame) return;
      frame.classList.remove("desk-sized", "pc-window-moved");
      for (const prop of ["width", "height", "maxHeight", "left", "top"]) frame.style[prop] = "";
    });
  }

  function tile() {
    const shown = WINDOWS.filter(([id, buttonId]) => {
      const panel = document.getElementById(id), button = document.getElementById(buttonId);
      if (panel && panel.hidden && button && !button.hidden) button.click();
      return !!(button && !button.hidden);
    });
    const width = Math.floor((window.innerWidth - GAP * (shown.length + 1)) / shown.length);
    shown.forEach(([id], i) => {
      saved[id] = { left: GAP + i * (width + GAP), top: 56, width: width, height: window.innerHeight - 56 - GAP };
    });
    keep();
    // After the shell has placed the windows that have just opened.
    setTimeout(() => shown.forEach(([id]) => apply(id)), 30);
  }

  let built = false;
  function build() {
    if (built || !frameOf("ledger-panel")) return;
    built = true;
    const backdrop = document.getElementById("pc-backdrop");
    if (backdrop) new MutationObserver(lower).observe(backdrop, { attributes: true, attributeFilter: ["style", "hidden"] });
    for (const [id] of WINDOWS) {
      const frame = frameOf(id);
      if (!frame) continue;
      const bar = frame.querySelector(".pc-window-bar"), close = bar.querySelector(".pc-window-close");
      const tiles = desk.el("button", { type: "button", class: "desk-tile", title: "Tile the Ledger, Collection and Outcomes side by side", text: "▥ Tile" });
      const reset = desk.el("button", { type: "button", class: "desk-untile", title: "Back to the usual size and place", text: "Reset size" });
      tiles.addEventListener("click", tile);
      reset.addEventListener("click", forget);
      bar.insertBefore(desk.el("span", { class: "desk-window-tools" }, tiles, reset), close);
      const grip = desk.el("button", { type: "button", class: "desk-grip", text: "◢",
        "aria-label": "Resize this window: drag, or use the arrow keys. Shift and the arrow keys move it." });
      frame.appendChild(grip);

      let drag = null;
      const start = () => {
        const r = frame.getBoundingClientRect();
        return { left: r.left, top: r.top, width: r.width, height: r.height };
      };
      grip.addEventListener("pointerdown", (e) => {
        if (e.button !== 0) return;
        e.preventDefault();
        drag = { id: e.pointerId, x: e.clientX, y: e.clientY, box: start() };
        try { grip.setPointerCapture(e.pointerId); } catch (err) { /* synthetic events */ }
      });
      grip.addEventListener("pointermove", (e) => {
        if (!drag || e.pointerId !== drag.id) return;
        saved[id] = { ...drag.box, width: drag.box.width + e.clientX - drag.x, height: drag.box.height + e.clientY - drag.y };
        apply(id);
      });
      const end = () => { if (drag) { drag = null; remember(id); } };
      grip.addEventListener("pointerup", end);
      grip.addEventListener("pointercancel", end);
      grip.addEventListener("keydown", (e) => {
        const step = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
        if (!step) return;
        e.preventDefault();
        e.stopPropagation();
        const box = start(), by = 24;
        if (e.shiftKey) { box.left += step[0] * by; box.top += step[1] * by; } else { box.width += step[0] * by; box.height += step[1] * by; }
        saved[id] = box;
        apply(id);
        remember(id);
      });
      // Moving by the title bar keeps a sized window's new place; a double-click there centres it again.
      bar.addEventListener("pointerup", (e) => { if (saved[id] && !e.target.closest("button")) setTimeout(() => remember(id), 0); });
      bar.addEventListener("dblclick", (e) => {
        if (e.target.closest("button")) return;
        delete saved[id];
        keep();
        frame.classList.remove("desk-sized");
        frame.style.width = frame.style.height = frame.style.maxHeight = "";
      });
      new MutationObserver(() => { if (!frame.hidden) setTimeout(() => apply(id), 0); }).observe(frame, { attributes: true, attributeFilter: ["hidden"] });
    }
  }
  desk.onRedraw(build);
})();
