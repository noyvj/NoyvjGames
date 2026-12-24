/* Continuum, Desktop page only.
 * R4-COPC-4: "Mission control", a wide layout with the City Views dashboard, civic map and flow diagram as three
 * docked panes. The dividers drag with the mouse and move with the arrow keys; their places are remembered.
 */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc" || !window.ContinuumUI) return;
  const UI = window.ContinuumUI;
  const KEY = "continuum-pc-panes";
  const size = { left: 40, top: 55 }; // percent: dashboard width, map height
  let win = null, grid = null, panes = null;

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
    win = UI.dialog({ id: "cx-mission", title: "Mission control", className: "cx-overlay--full" });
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
  }

  UI.ready(() => {
    const bar = document.querySelector(".game-toolbar");
    if (!bar) return;
    const button = UI.button("\ud83e\udded", openMission, "secondary");
    button.id = "pc-mission-button";
    button.title = "Mission control";
    button.setAttribute("aria-label", "Mission control: dashboard, civic map and flow diagram side by side");
    bar.appendChild(button);
    UI.onRender(draw);
  });
  window.ContinuumLayouts = { openMission };
})();
