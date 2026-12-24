/* Continuum, phone layout -- R4-COMO-10: a cap on the 3D frame rate and pixel density, to save battery and heat.
 * The choice is per device (localStorage), read by render3d.js; the defaults are gentle on phones. It is loaded
 * before render3d.js and adds its two rows to Settings once the game is ready.
 */
(function () {
  "use strict";
  const KEY = "continuum-render-v1";
  const DEFAULTS = { fps: 45, ratio: 1.5, lowPower: false, detail: "standard" };
  const FPS = [[30, "30 a second"], [45, "45 a second"], [60, "60 a second"], [0, "No cap"]];
  const RATIOS = [[1, "1\u00d7 (lightest)"], [1.5, "1.5\u00d7"], [2, "2\u00d7 (sharpest)"]];
  let state = read();

  function read() {
    const out = Object.assign({}, DEFAULTS);
    try {
      const saved = JSON.parse(localStorage.getItem(KEY) || "null");
      if (saved) {
        if (FPS.some((f) => f[0] === saved.fps)) out.fps = saved.fps;
        if (RATIOS.some((r) => r[0] === saved.ratio)) out.ratio = saved.ratio;
        out.lowPower = saved.lowPower === true;
        if (["small", "standard", "large"].includes(saved.detail)) out.detail = saved.detail;
      }
    } catch (err) { /* defaults */ }
    return out;
  }

  function set(patch) {
    state = Object.assign({}, state, patch);
    try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (err) { /* this visit only */ }
    if (window.ContinuumVisual && window.ContinuumVisual.applyQuality) window.ContinuumVisual.applyQuality();
    document.dispatchEvent(new CustomEvent("continuum-quality"));
  }

  window.ContinuumQuality = { get: () => Object.assign({}, state), set };

  document.addEventListener("continuum-ready", () => {
    if (window.NOYVJ_LAYOUT === "pc" || !window.ContinuumUI) return;
    const UI = window.ContinuumUI;
    const panel = document.getElementById("settings-panel");
    if (!panel) return;
    const block = UI.el("div", "cx-quality");
    const row = (label, id, options, key) => {
      const holder = UI.el("div", "settings-row");
      const name = UI.el("label", "settings-row-label", label);
      name.htmlFor = id;
      const select = document.createElement("select");
      select.id = id;
      options.forEach(([value, text]) => select.appendChild(new Option(text, String(value))));
      select.value = String(state[key]);
      select.addEventListener("change", () => set({ [key]: Number(select.value) }));
      document.addEventListener("continuum-quality", () => { select.value = String(state[key]); });
      holder.append(name, select);
      block.appendChild(holder);
    };
    row("3D frame rate cap", "quality-fps-select", FPS, "fps");
    row("3D sharpness (pixel density)", "quality-ratio-select", RATIOS, "ratio");
    panel.insertBefore(block, panel.lastElementChild);
  });
})();
