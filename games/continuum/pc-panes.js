/* Continuum, Desktop page only.
 * R4-COPC-4: "Mission control", a wide layout with the City Views dashboard, civic map and flow diagram as three
 * docked panes. The dividers drag with the mouse and move with the arrow keys; their places are remembered.
 * R4-COPC-9: three window layouts on F1 to F3, also as buttons: Builder (the scene alone), Council (mission
 * control), Archive (the Log window and the docked log).
 */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc" || !window.ContinuumUI) return;
  const UI = window.ContinuumUI;
  const KEY = "continuum-pc-panes";
  const LAYOUTS = [["builder", "Builder", "F1"], ["council", "Council", "F2"], ["archive", "Archive", "F3"]];
  const size = { left: 40, top: 55 }; // percent: dashboard width, map height
  let win = null, grid = null, panes = null, current = "builder";

  try {
    const saved = JSON.parse(localStorage.getItem(KEY) || "null");
    if (saved) for (const k of ["left", "top"]) if (Number.isFinite(saved[k])) size[k] = Math.max(20, Math.min(75, saved[k]));
  } catch (err) { /* defaults */ }

  function applySizes() {
    grid.style.setProperty("--cx-left", size.left + "%");
    grid.style.setProperty("--cx-top", size.top + "%");
    grid.querySelectorAll("[role=separator]").forEach((s) => s.setAttribute("aria-valuenow", Math.round(size[s.dataset.side])));
  }

  function resize(side, value) {
    size[side] = Math.max(20, Math.min(75, value));
    applySizes();
    try { localStorage.setItem(KEY, JSON.stringify(size)); } catch (err) { /* not kept */ }
  }

  function divider(side, label) {
    const bar = UI.el("div", "cx-divider cx-divider--" + side);
    const across = side === "left"; // a divider that moves left and right
    bar.dataset.side = side;
    bar.tabIndex = 0;
    bar.setAttribute("role", "separator");
    bar.setAttribute("aria-orientation", across ? "vertical" : "horizontal");
    bar.setAttribute("aria-valuemin", "20");
    bar.setAttribute("aria-valuemax", "75");
    bar.setAttribute("aria-label", label);
    bar.addEventListener("keydown", (e) => {
      const step = { ArrowLeft: -3, ArrowUp: -3, ArrowRight: 3, ArrowDown: 3 }[e.key];
      if (step) resize(side, size[side] + step);
      else if (e.key === "Home") resize(side, 20);
      else if (e.key === "End") resize(side, 75);
      else return;
      e.preventDefault();
    });
    bar.addEventListener("pointerdown", (e) => { e.preventDefault(); bar.setPointerCapture(e.pointerId); });
    bar.addEventListener("pointermove", (e) => {
      if (!bar.hasPointerCapture(e.pointerId)) return;
      const box = (across ? grid : grid.querySelector(".cx-pane-stack")).getBoundingClientRect();
      resize(side, across ? ((e.clientX - box.left) / box.width) * 100 : ((e.clientY - box.top) / box.height) * 100);
    });
    return bar;
  }

  function pane(title, cls) {
    const section = UI.el("section", "cx-pane " + cls);
    section.tabIndex = 0;
    section.setAttribute("aria-label", title);
    section.appendChild(UI.el("h3", "cx-pane-title", title));
    return section;
  }

  function build() {
    if (win) return;
    win = UI.dialog({ id: "cx-mission", title: "Mission control", className: "cx-overlay--full", onClose: () => mark("builder") });
    grid = UI.el("div", "cx-mission-grid");
    const dash = pane("Dashboard", "cx-pane--dash");
    const map = pane("Civic map", "cx-pane--map");
    const flow = pane("Flow diagram", "cx-pane--flow");
    panes = {
      dash: UI.el("div", "views-dashboard"), mapSvg: UI.el("div"), mapCaption: UI.el("p", "row-blurb"),
      flowSvg: UI.el("div"), flowCaption: UI.el("p", "row-blurb"),
    };
    dash.appendChild(panes.dash);
    map.append(panes.mapSvg, panes.mapCaption);
    flow.append(panes.flowSvg, panes.flowCaption);
    const stack = UI.el("div", "cx-pane-stack");
    stack.append(map, divider("top", "Divider between the map and the flow diagram"), flow);
    grid.append(dash, divider("left", "Divider between the dashboard and the map"), stack);
    win.body.appendChild(grid);
    applySizes();
  }

  function draw() {
    if (!win || !win.isOpen()) return;
    UI.call("render_view_panes", panes.dash, panes.mapSvg, panes.mapCaption, panes.flowSvg, panes.flowCaption);
  }

  function openMission() {
    if (!window.pyodide) return;
    build();
    win.open();
    draw();
    mark("council");
  }

  function mark(name) {
    current = name;
    document.querySelectorAll(".cx-layout-button").forEach((b) =>
      b.setAttribute("aria-pressed", b.dataset.layout === current ? "true" : "false"));
  }

  function closeAll() {
    if (win) win.close();
    document.querySelectorAll(".pc-window-frame:not([hidden]) .pc-window-close").forEach((b) => b.click());
    const dock = document.getElementById("cx-logdock");
    if (dock && !dock.hidden) document.getElementById("pc-logdock-button").click();
  }

  function layout(name) {
    closeAll();
    if (name === "council") openMission();
    else if (name === "archive") {
      const log = document.getElementById("pc-open-pc-log-panel");
      if (log) log.click();
      const button = document.getElementById("pc-logdock-button");
      if (button && button.getClientRects().length) button.click();
    }
    mark(name);
  }

  document.addEventListener("keydown", (e) => {
    const found = LAYOUTS.find((l) => l[2] === e.key);
    if (!found || e.ctrlKey || e.metaKey || e.altKey || e.shiftKey || !window.pyodide) return;
    e.preventDefault(); // F1 and F3 are the browser's help and find
    e.stopImmediatePropagation();
    layout(found[0]);
  }, true);

  UI.ready(() => {
    const bar = document.getElementById("pc-stagebar") || document.querySelector(".game-toolbar");
    if (!bar) return;
    const group = UI.el("div", "cx-layouts");
    group.setAttribute("role", "group");
    group.setAttribute("aria-label", "Window layout");
    LAYOUTS.forEach(([id, label, key]) => {
      const b = UI.button(label, () => layout(id), "secondary cx-layout-button");
      b.dataset.layout = id;
      b.title = label + " layout (" + key + ")";
      b.setAttribute("aria-keyshortcuts", key);
      group.appendChild(b);
    });
    bar.appendChild(group);
    mark("builder");
    UI.onRender(draw);
  });
  window.ContinuumLayouts = { layout, openMission };
})();
