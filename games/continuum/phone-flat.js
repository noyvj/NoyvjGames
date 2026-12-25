/* Continuum, phone layout -- R4-COMO-6: a low-power 2D view for old phones. It replaces the 3D scene with a flat
 * illustrated map of the settlement and keeps the same tap sheet. It is chosen in Settings or the first-run picker
 * (the 3D engine is then not started at all), and it also stands in when the 3D layer could not start.
 */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT === "pc") return;
  const media = window.matchMedia("(max-width: 640px)");
  const NS = "http://www.w3.org/2000/svg";
  let failed = false; // the 3D layer never became ready
  let map = null;

  const chosen = () => !!(window.ContinuumQuality && window.ContinuumQuality.get().lowPower);
  const on = () => media.matches && (chosen() || failed);

  function shape(tag, attrs, parent) {
    const node = document.createElementNS(NS, tag);
    Object.keys(attrs).forEach((k) => node.setAttribute(k, attrs[k]));
    if (parent) parent.appendChild(node);
    return node;
  }

  // Flat drawings, one per kind of building, centred on 0,0 in a 1.3-unit box.
  const ART = {
    town_centre: [["rect", { x: -0.45, y: -0.1, width: 0.9, height: 0.55, fill: "#e4cf9f" }], ["path", { d: "M-0.6 -0.1 L0 -0.6 L0.6 -0.1 Z", fill: "#b04a2f" }]],
    house: [["rect", { x: -0.35, y: -0.05, width: 0.7, height: 0.45, fill: "#d9b77e" }], ["path", { d: "M-0.48 -0.05 L0 -0.5 L0.48 -0.05 Z", fill: "#8a5a34" }]],
    silo: [["rect", { x: -0.28, y: -0.25, width: 0.56, height: 0.68, rx: 0.1, fill: "#b08d57" }], ["path", { d: "M-0.36 -0.22 L0 -0.55 L0.36 -0.22 Z", fill: "#7a5a34" }]],
    fire: [["circle", { cx: 0, cy: 0.1, r: 0.36, fill: "#8a8a8a" }], ["path", { d: "M0 -0.45 C0.35 -0.05 0.25 0.3 0 0.3 C-0.25 0.3 -0.35 -0.05 0 -0.45 Z", fill: "#f08a2c" }]],
    bench: [["rect", { x: -0.45, y: 0, width: 0.9, height: 0.28, fill: "#8a6a44" }], ["rect", { x: -0.2, y: -0.25, width: 0.4, height: 0.25, fill: "#77777f" }]],
    plot: [["rect", { x: -0.5, y: -0.3, width: 1, height: 0.66, fill: "#d4b95a" }], ["path", { d: "M-0.45 -0.12 H0.45 M-0.45 0.05 H0.45 M-0.45 0.22 H0.45", stroke: "#8e7420", "stroke-width": 0.07 }]],
    water: [["path", { d: "M-0.55 -0.1 Q-0.28 -0.35 0 -0.1 T0.55 -0.1 M-0.55 0.22 Q-0.28 -0.03 0 0.22 T0.55 0.22", stroke: "#3d7fae", "stroke-width": 0.14, fill: "none" }]],
    tower: [["rect", { x: -0.25, y: -0.5, width: 0.5, height: 0.95, fill: "#5f7f9f" }], ["path", { d: "M-0.25 -0.2 H0.25 M-0.25 0.1 H0.25", stroke: "#cfe4f5", "stroke-width": 0.08 }]],
    factory: [["rect", { x: -0.48, y: -0.05, width: 0.96, height: 0.48, fill: "#6b6258" }], ["rect", { x: 0.18, y: -0.55, width: 0.18, height: 0.52, fill: "#4c453d" }]],
    ring: [["circle", { cx: 0, cy: 0, r: 0.42, fill: "none", stroke: "#4fbfb8", "stroke-width": 0.14 }], ["circle", { cx: 0, cy: 0, r: 0.1, fill: "#8890c8" }]],
  };
  const KIND = {
    town_centre: "town_centre", shelter: "house", granary: "silo", hearth: "fire", toolworks: "bench", foragers: "silo",
    gatherers: "bench", farm: "plot", canal: "water", public_works: "tower", guildhall: "house", factory: "factory",
    sanitation: "water", planners: "tower", transit: "bench", rings: "ring", relay: "tower",
  };

  function draw() {
    const stage = document.getElementById("visual-stage");
    const show = on();
    document.body.classList.toggle("cx-flat", show);
    if (map) map.hidden = !show;
    if (!show || !stage || !window.ContinuumUI) return;
    if (!map) {
      map = window.ContinuumUI.el("div", "cx-flatmap");
      map.id = "cx-flatmap";
      stage.appendChild(map);
    }
    const rows = window.ContinuumUI.json("inspect_station_list") || [];
    const key = JSON.stringify(rows);
    if (map.dataset.key === key) return;
    map.dataset.key = key;
    const focused = document.activeElement && document.activeElement.getAttribute("data-station");
    map.textContent = "";
    const svg = shape("svg", { viewBox: "-5 -5 10 10", role: "group", "aria-label": "Flat map of the settlement" }, map);
    shape("circle", { cx: 0, cy: 0, r: 4.85, fill: "#86b76a" }, svg);
    shape("path", { d: "M-4.7 1.4 Q-2 0.2 0 1.6 T4.7 1", stroke: "#7fb6d9", "stroke-width": 0.5, fill: "none" }, svg);
    rows.forEach((r) => shape("path", { d: "M0 0 L" + r.x + " " + r.z, stroke: "#d9c48f", "stroke-width": 0.14 }, svg));
    rows.forEach((r) => {
      const g = shape("g", { transform: "translate(" + r.x + " " + r.z + ")", role: "button", tabindex: "0",
        "data-station": r.id, "aria-label": r.name + (r.text ? ", " + r.text : ""), class: "cx-station" }, svg);
      shape("circle", { cx: 0, cy: 0, r: 0.72, fill: "#efe3c2", stroke: "#8a6a44", "stroke-width": 0.08 }, g);
      (ART[KIND[r.shape]] || ART.house).forEach(([tag, attrs]) => shape(tag, attrs, g));
      const label = shape("text", { x: 0, y: 1.08, "text-anchor": "middle", class: "cx-station-name" }, g);
      label.textContent = r.name + (r.count ? " " + r.count : "");
      const open = () => window.ContinuumSheet.show(r.id);
      g.addEventListener("click", open);
      g.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); open(); } });
      if (focused === r.id) g.focus({ preventScroll: true });
    });
  }

  function refresh() {
    draw();
    if (window.ContinuumScenePhone) window.ContinuumScenePhone.apply();
  }

  document.addEventListener("continuum-quality", () => {
    // Turning the flat map off later starts the 3D layer that was skipped at boot.
    const visual = window.ContinuumVisual;
    if (!chosen() && visual && window.pyodide && window.ContinuumScene && !window.ContinuumScene.ready()) {
      visual.init(window.pyodide);
    }
    refresh();
  });

  document.addEventListener("continuum-ready", () => {
    const UI = window.ContinuumUI;
    if (!UI) return;
    const panel = document.getElementById("settings-panel");
    if (panel) {
      const row = UI.el("div", "settings-row cx-quality");
      const label = UI.el("label", "settings-checkbox-label");
      const box = document.createElement("input");
      box.type = "checkbox";
      box.id = "low-power-checkbox";
      box.checked = chosen();
      box.addEventListener("change", () => window.ContinuumQuality.set({ lowPower: box.checked }));
      document.addEventListener("continuum-quality", () => { box.checked = chosen(); });
      label.append(box, " Low-power flat map instead of 3D (for older phones)");
      row.appendChild(label);
      panel.insertBefore(row, panel.lastElementChild);
    }
    UI.onRender(draw);
    if (window.ContinuumPhone) window.ContinuumPhone.onChange(draw);
    setTimeout(() => {
      failed = !chosen() && !!window.ContinuumScene && !window.ContinuumScene.ready();
      refresh();
    }, 2500);
    refresh();
  });

  window.ContinuumFlat = { on };
})();
