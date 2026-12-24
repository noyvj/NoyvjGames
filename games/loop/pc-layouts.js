// Desktop only: remember which windows and fold-outs are open (and where the windows sit) as "Planning" or "Review",
// and switch with F1 and F2. A browser preference, never in a save.
(function () {
  "use strict";
  const bus = window.LoopBus;
  if (!bus || !bus.pc || !window.LoopWindows) return;
  const el = bus.el;
  const KEY = "loop-layouts";
  const NAMES = ["Planning", "Review"];
  let layouts = bus.load(KEY, {}) || {};
  let hide = 0;

  const toast = el("p", { id: "loop-layout-toast", class: "loop-layout-toast", role: "status" });
  toast.hidden = true;
  document.body.append(toast);
  function say(text) {
    toast.textContent = text;
    toast.hidden = false;
    clearTimeout(hide);
    hide = setTimeout(() => { toast.hidden = true; }, 2500);
  }

  const OWN = "loop-layout-panel";
  const specs = () => (window.NOYVJ_PC_WINDOWS || []).concat((window.NOYVJ_PC_COMPOSITES || []).map((c) => ({ panel: c.id, toggle: null })))
    .filter((s) => s.panel !== OWN && document.getElementById(s.panel));
  const folds = () => Array.from(document.querySelectorAll("#game details[id]"));
  const frameOf = (panel) => panel.closest(".pc-window-frame");

  function capture() {
    const open = specs().filter((s) => !document.getElementById(s.panel).hidden).map((s) => {
      const box = frameOf(document.getElementById(s.panel)).getBoundingClientRect();
      return { panel: s.panel, left: Math.round(box.left), top: Math.round(box.top) };
    });
    return { open, folds: Object.fromEntries(folds().map((d) => [d.id, d.open])) };
  }

  function save(name) {
    layouts[name] = capture();
    bus.store(KEY, layouts);
    draw();
    say("Layout saved as " + name + ".");
  }

  function restore(name) {
    const layout = layouts[name];
    if (!layout || !Array.isArray(layout.open)) return say("Nothing saved as " + name + " yet: open the Menu, then Layouts.");
    specs().forEach((s) => {
      const panel = document.getElementById(s.panel);
      const want = layout.open.some((entry) => entry.panel === s.panel);
      if (want === !panel.hidden) return;
      const toggle = s.toggle && document.getElementById(s.toggle);
      if (toggle) toggle.click(); else panel.hidden = !want;
    });
    folds().forEach((d) => { if (layout.folds && d.id in layout.folds) d.open = !!layout.folds[d.id]; });
    const menu = document.getElementById("pc-menu-panel");
    if (menu) menu.hidden = true;
    document.getElementById(OWN).hidden = true;
    // The shell places a window as it opens; put ours back where they were just after that.
    setTimeout(() => layout.open.forEach((entry) => {
      const panel = document.getElementById(entry.panel);
      const frame = panel && !panel.hidden && frameOf(panel);
      if (!frame) return;
      frame.classList.add("pc-window-moved");
      frame.style.left = Math.max(0, Math.min(entry.left, window.innerWidth - 120)) + "px";
      frame.style.top = Math.max(0, Math.min(entry.top, window.innerHeight - 56)) + "px";
    }), 0);
    say(name + " layout.");
  }

  const rows = NAMES.map((name, i) => el("div", { class: "loop-layout-row" },
    el("b", { text: name + " (F" + (i + 1) + ")" }),
    el("button", { type: "button", class: "secondary", text: "Save this layout", "aria-label": "Save this layout as " + name, onclick: () => save(name) }),
    el("button", { type: "button", class: "secondary", "data-open": name, text: "Open", "aria-label": "Open the " + name + " layout", onclick: () => restore(name) })));
  const panel = window.LoopWindows.make(OWN, "Layouts", "🗂 Layouts", draw);
  panel.append(el("p", { text: "Set up your windows and fold-outs, then save them. This window is not part of a layout." }), ...rows);

  function draw() {
    NAMES.forEach((name) => { panel.querySelector('[data-open="' + name + '"]').disabled = !layouts[name]; });
  }

  document.addEventListener("keydown", (e) => {
    const name = { F1: NAMES[0], F2: NAMES[1] }[e.key];
    if (!name || e.ctrlKey || e.metaKey || e.altKey || e.shiftKey) return;
    e.preventDefault(); // F1 is the browser's help key
    if (!bus.blocked()) restore(name);
  });
  draw();
})();
