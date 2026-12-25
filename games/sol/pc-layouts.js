// Desktop: two window layouts, "Mining" (F1) and "Research" (F2): which windows are open and where they are docked.
// "Save as" keeps the current screen under that name. Kept per device; before the first save each has a preset.
(function () {
  "use strict";
  const ui = window.SolUI;
  const { el, byId } = ui;
  const STORE = "sol-layouts";
  const PRESETS = {
    Mining: { open: ["overview-panel", "governor-report-panel"], side: { "overview-panel": "right", "governor-report-panel": "left" }, width: {} },
    Research: { open: ["pc-research-panel", "build-plan-panel"], side: { "pc-research-panel": "left", "build-plan-panel": "right" }, width: {} },
  };

  const toggleOf = (id) => ((window.NOYVJ_PC_WINDOWS || []).find((w) => w.panel === id) || {}).toggle;
  const frames = () => [...document.querySelectorAll(".pc-window-frame:not(.pc-menu-frame)")];

  function current() {
    const docks = ui.docks.state();
    return { open: frames().filter((f) => !f.hidden).map((f) => f.children[1].id), side: docks.side, width: docks.width };
  }
  function apply(name) {
    const layout = ui.get(STORE, {})[name] || PRESETS[name];
    frames().forEach((frame) => {
      if (!frame.hidden && !layout.open.includes(frame.children[1].id)) frame.querySelector(".pc-window-close").click();
    });
    ui.docks.restore(layout);
    layout.open.forEach((id) => {
      if (!byId(id)) return;
      const toggle = byId(toggleOf(id));
      if (toggle && toggle.hidden) return;
      ui.openPanel(toggleOf(id), id);
    });
    ui.docks.layout();
    ui.toast(name + " layout");
  }
  function keep(name) {
    const all = ui.get(STORE, {});
    all[name] = current();
    ui.set(STORE, all);
    ui.toast("Saved this screen as " + name);
  }

  ui.ready.then(() => {
    const panel = byId("pc-menu-panel");
    const group = el("div", { class: "pc-menu-group", id: "sol-layout-group" }, [el("h3", { text: "Layouts" })]);
    Object.keys(PRESETS).forEach((name, i) => {
      group.append(el("button", { type: "button", class: "secondary", text: name + " (F" + (i + 1) + ")", "aria-label": name + " layout",
        onclick: () => setTimeout(() => apply(name), 0) }));
      group.append(el("button", { type: "button", class: "secondary", text: "Save", "aria-label": "Save this screen as " + name,
        onclick: () => setTimeout(() => keep(name), 0) }));
      ui.keys.register({ id: "layout-" + name.toLowerCase(), label: name + " layout", def: "F" + (i + 1), run: () => apply(name) });
    });
    panel.insertBefore(group, byId("pc-menu-display"));
  });
})();
