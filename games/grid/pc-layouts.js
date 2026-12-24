// Desktop page only. R4-GRPC-6: two saved window layouts, "Planner" (F1) and "Review" (F2). A layout is which windows
// are open and where they sit; Shift with the key (or "Save layout") keeps what is on screen now.
(function () {
  "use strict";
  const View = window.GridView;
  const Keys = window.GridPcKeys;
  if (!View || !View.isPc || !Keys) return;
  const STORE = "grid-pc-layouts";
  const NAMES = { planner: "Planner", review: "Review" };
  let saved = {};
  try { saved = JSON.parse(localStorage.getItem(STORE)) || {}; } catch (error) { saved = {}; }
  let current = null;

  // Every window a layout may open: the game's own (with their toggle button) and the Desktop composites.
  function specs() {
    const own = (window.NOYVJ_PC_WINDOWS || []).map((spec) => ({ panel: spec.panel, toggle: spec.toggle }));
    return own.concat((window.NOYVJ_PC_COMPOSITES || []).map((spec) => ({ panel: spec.id, toggle: null })));
  }

  const frameOf = (panel) => panel.closest(".pc-window-frame");

  function defaults(name) {
    const wide = window.innerWidth;
    if (name === "planner") {
      const width = Math.min(380, Math.round(wide * 0.3));
      return { "weather-log-panel": { left: wide - width - 16, top: 130, width } };
    }
    const width = Math.min(620, Math.floor((wide - 48) / 2));
    const left = Math.max(8, Math.floor((wide - 2 * width - 16) / 2));
    return { "summary-panel": { left, top: 90, width }, "career-panel": { left: left + width + 16, top: 90, width } };
  }

  function setOpen(spec, open) {
    const panel = document.getElementById(spec.panel);
    if (!panel || panel.hidden !== open) return;
    if (spec.toggle) View.press(spec.toggle);
    else panel.hidden = !open;
  }

  function apply(name) {
    const layout = saved[name] || defaults(name);
    current = name;
    // Layout windows sit beside the board, so the page behind them stays usable.
    document.documentElement.dataset.gridLayout = name;
    for (const spec of specs()) setOpen(spec, spec.panel in layout);
    if (name === "planner") {
      const chart = document.getElementById("supplychart-panel");
      if (chart) chart.open = true;
    }
    watchBackdrop();
    // After the shell has placed each window, move it to where this layout keeps it.
    setTimeout(() => {
      for (const [id, place] of Object.entries(layout)) {
        const panel = document.getElementById(id);
        const frame = panel && frameOf(panel);
        if (!frame) continue;
        frame.classList.add("pc-window-moved", "grid-layout-window");
        frame.style.width = `${Math.min(place.width, window.innerWidth - 16)}px`;
        frame.style.left = `${Math.max(0, Math.min(place.left, window.innerWidth - 120))}px`;
        frame.style.top = `${Math.max(0, Math.min(place.top, window.innerHeight - 80))}px`;
      }
    }, 0);
    Keys.say(`${NAMES[name]} layout. Shift+${name === "planner" ? "F1" : "F2"} saves the windows as they are now.`);
  }

  function save(name) {
    const layout = {};
    for (const spec of specs()) {
      const panel = document.getElementById(spec.panel);
      if (!panel || panel.hidden) continue;
      const box = frameOf(panel).getBoundingClientRect();
      layout[spec.panel] = { left: Math.round(box.left), top: Math.round(box.top), width: Math.round(box.width) };
    }
    saved[name] = layout;
    try { localStorage.setItem(STORE, JSON.stringify(saved)); } catch (error) { /* this visit only */ }
    Keys.say(`Saved the windows as your ${NAMES[name]} layout (${Object.keys(layout).length} open).`);
  }

  // Closing the last window ends the layout, so ordinary windows are centred and dimmed again.
  let watching = false;
  function watchBackdrop() {
    const backdrop = document.getElementById("pc-backdrop");
    if (!backdrop || watching) return;
    watching = true;
    new MutationObserver(() => {
      if (!backdrop.hidden) return;
      delete document.documentElement.dataset.gridLayout;
      current = null;
      document.querySelectorAll(".grid-layout-window").forEach((frame) => {
        frame.classList.remove("grid-layout-window", "pc-window-moved");
        frame.style.width = frame.style.left = frame.style.top = "";
      });
    }).observe(backdrop, { attributes: true, attributeFilter: ["hidden"] });
  }

  for (const [name, key] of [["planner", "F1"], ["review", "F2"]]) {
    Keys.add({ key, label: NAMES[name], run: (event) => (event && event.shiftKey ? save(name) : apply(name)) });
  }

  const keep = View.el("button", "secondary pc-fkey", "Save layout");
  keep.type = "button";
  keep.id = "pc-layout-save";
  keep.title = "Keep the windows open now as the layout you last switched to (Shift+F1 or Shift+F2)";
  keep.addEventListener("click", () => {
    if (current) save(current);
    else Keys.say("Switch to Planner or Review first, arrange the windows, then save.");
  });
  Keys.extra(keep);
})();
