// R4-THPC-8, Desktop only: named window layouts, "Forecasting" (F1) and "Review" (F2). Each starts with a sensible
// set of windows and can be replaced by saving the windows as they are. A browser preference, never in a save.
(function () {
  "use strict";
  const desk = window.ThawDesk;
  if (!desk) return;
  const { el } = desk;

  const KEY = "thaw-desk-layouts", OWN = "desk-layouts-panel";
  const NAMES = ["Forecasting", "Review"];
  // Left and width are shares of the window, so the starting layouts fit any screen.
  const DEFAULTS = {
    Forecasting: [{ panel: "pc-planner-panel", x: 0.01, w: 0.48 }, { panel: "desk-chart-panel", x: 0.51, w: 0.48 }],
    Review: [{ panel: "desk-data-panel", x: 0.01, w: 0.48 }, { panel: "desk-log-panel", x: 0.51, w: 0.48 }],
  };
  let saved = desk.load(KEY, {}) || {};

  const toast = el("p", { id: "desk-layout-toast", class: "desk-toast", role: "status" });
  toast.hidden = true;
  document.body.append(toast);
  let timer = 0;
  function say(text) {
    toast.textContent = text;
    toast.hidden = false;
    clearTimeout(timer);
    timer = setTimeout(() => { toast.hidden = true; }, 2500);
  }

  const specs = () => (window.NOYVJ_PC_WINDOWS || []).concat((window.NOYVJ_PC_COMPOSITES || []).map((c) => ({ panel: c.id, toggle: null })))
    .filter((s) => s.panel !== OWN && document.getElementById(s.panel));
  const frameOf = (panel) => panel.closest(".pc-window-frame");

  function setOpen(spec, want) {
    const panel = document.getElementById(spec.panel);
    if (want === !panel.hidden) return;
    const toggle = spec.toggle && document.getElementById(spec.toggle);
    if (toggle) toggle.click(); else panel.hidden = !want;
    if (panel.hidden === want) panel.hidden = !want;
  }

  function save(name) {
    const open = specs().filter((s) => !document.getElementById(s.panel).hidden).map((s) => {
      const box = frameOf(document.getElementById(s.panel)).getBoundingClientRect();
      return { panel: s.panel, x: box.left / window.innerWidth, y: box.top / window.innerHeight, w: box.width / window.innerWidth };
    });
    saved[name] = open;
    desk.store(KEY, saved);
    say(`Layout saved as ${name} (${open.length} window${open.length === 1 ? "" : "s"}).`);
  }

  function restore(name) {
    const layout = Array.isArray(saved[name]) ? saved[name] : DEFAULTS[name];
    const menu = document.getElementById("pc-menu-panel");
    if (menu) menu.hidden = true;
    document.getElementById(OWN).hidden = true;
    specs().forEach((s) => setOpen(s, layout.some((entry) => entry.panel === s.panel)));
    // The shell places a window as it opens; ours go where the layout says just after that.
    setTimeout(() => layout.forEach((entry) => {
      const panel = document.getElementById(entry.panel);
      const frame = panel && !panel.hidden && frameOf(panel);
      if (!frame) return;
      frame.classList.add("pc-window-moved");
      frame.style.width = Math.round(Math.max(0.2, Math.min(1, entry.w || 0.48)) * window.innerWidth) + "px";
      frame.style.left = Math.round(Math.max(0, Math.min(0.9, entry.x || 0)) * window.innerWidth) + "px";
      frame.style.top = Math.round(Math.max(0, Math.min(0.8, entry.y === undefined ? 0.08 : entry.y)) * window.innerHeight) + "px";
      // A width set by a layout is dropped once the window is closed.
      new MutationObserver((records, observer) => {
        if (panel.hidden) { frame.style.width = ""; observer.disconnect(); }
      }).observe(panel, { attributes: true, attributeFilter: ["hidden"] });
    }), 0);
    say(`${name} layout.`);
  }

  const panel = desk.windowPanel(OWN, "Window layouts", "\u{1F5C2} Window layouts", "Details");
  panel.append(el("p", { text: "F1 opens Forecasting and F2 opens Review. To change one, arrange your windows and save them under its name. This window is not part of a layout." }),
    ...NAMES.map((name, i) => el("div", { class: "desk-tools" }, el("b", { text: `${name} (F${i + 1})` }),
      el("button", { type: "button", class: "secondary", text: "Open", "aria-label": "Open the " + name + " layout", onclick: () => restore(name) }),
      el("button", { type: "button", class: "secondary", text: "Save current windows", "aria-label": "Save current windows as " + name, onclick: () => save(name) }),
      el("button", { type: "button", class: "secondary", text: "Back to the starting set", "aria-label": "Reset the " + name + " layout",
        onclick: () => { delete saved[name]; desk.store(KEY, saved); say(name + " is back to its starting set."); } }))));

  document.addEventListener("keydown", (e) => {
    const name = { F1: NAMES[0], F2: NAMES[1] }[e.key];
    if (!name || e.ctrlKey || e.metaKey || e.altKey || e.shiftKey) return;
    e.preventDefault(); // F1 is the browser's help key
    if (!desk.blocked()) restore(name);
  });
})();
