/* Continuum, Desktop page only -- R4-COPC-5: W A S D (and resting the mouse at an edge of the scene) move the
 * camera, Q and E turn it, Shift makes both faster. Keys are read by physical position, so the letters' places are
 * the same on any layout. The arrow presets, drag and wheel still work as before.
 */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT !== "pc" || !window.ContinuumUI) return;
  const UI = window.ContinuumUI;
  const KEYS = { KeyW: [0, 1, 0], KeyS: [0, -1, 0], KeyA: [1, 0, 0], KeyD: [-1, 0, 0], KeyQ: [0, 0, 1], KeyE: [0, 0, -1] };
  const EDGE = 28; // px from the rim of the scene
  const PAN = 420; // drag pixels per second
  const TURN = 1.6; // radians per second
  const EDGE_KEY = "continuum-edge-pan";
  const held = new Set();
  let fast = false;
  let edge = null; // {dx, dy, since}
  let frame = 0;
  let last = 0;

  const typing = (t) => !!t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.tagName === "SELECT" || t.isContentEditable);
  const busy = (t) => UI.anyDialogOpen() || document.body.classList.contains("screensaver-on") ||
    (t && t.closest && !!t.closest("[role='dialog']:not([hidden]), [role=menu]"));
  const usable = () => window.ContinuumScene && window.ContinuumScene.is3dVisible() && window.ContinuumCamera.move;

  function step(now) {
    frame = 0;
    const dt = Math.min(0.05, Math.max(0, (now - last) / 1000));
    last = now;
    let dx = 0, dy = 0, turn = 0;
    held.forEach((code) => { dx += KEYS[code][0]; dy += KEYS[code][1]; turn += KEYS[code][2]; });
    if (edge && now - edge.since > 220) { dx += edge.dx; dy += edge.dy; }
    if (usable() && (dx || dy || turn)) {
      const k = fast ? 2.5 : 1;
      window.ContinuumCamera.move(dx * PAN * k * dt, dy * PAN * k * dt, turn * TURN * (fast ? 2 : 1) * dt);
    }
    if (held.size || edge) frame = requestAnimationFrame(step);
  }
  function run() {
    if (frame) return;
    last = performance.now();
    frame = requestAnimationFrame(step);
  }
  function stop() { held.clear(); edge = null; }

  document.addEventListener("keydown", (e) => {
    fast = e.shiftKey;
    if (!KEYS[e.code] || e.ctrlKey || e.metaKey || e.altKey || typing(e.target) || busy(e.target) || !usable()) return;
    if (window.ContinuumKeys && window.ContinuumKeys.actionFor(e.key)) return; // a key the player gave to something else
    e.preventDefault();
    held.add(e.code);
    run();
  });
  document.addEventListener("keyup", (e) => { fast = e.shiftKey; held.delete(e.code); });
  window.addEventListener("blur", stop);

  function edgeOn() { try { return localStorage.getItem(EDGE_KEY) !== "off"; } catch (err) { return true; } }

  document.addEventListener("pointermove", (e) => {
    const container = document.getElementById("visual3d-container");
    const over = e.pointerType === "mouse" && !e.buttons && container && e.target.tagName === "CANVAS" && container.contains(e.target);
    let dx = 0, dy = 0;
    if (over && edgeOn() && !UI.anyDialogOpen()) {
      const r = container.getBoundingClientRect();
      if (e.clientX - r.left < EDGE) dx = 1;
      else if (r.right - e.clientX < EDGE) dx = -1;
      if (e.clientY - r.top < EDGE) dy = 1;
      else if (r.bottom - e.clientY < EDGE) dy = -1;
    }
    if (!dx && !dy) { edge = null; return; }
    edge = { dx, dy, since: edge ? edge.since : performance.now() };
    run();
  });
  document.addEventListener("pointerleave", () => { edge = null; });
  document.addEventListener("pointerdown", () => { edge = null; });

  UI.ready(() => {
    UI.hint("WASD Q E", "Move and turn");
    const panel = document.getElementById("settings-panel");
    if (!panel) return;
    const row = UI.el("div", "settings-row");
    const label = UI.el("label", "settings-checkbox-label");
    const box = document.createElement("input");
    box.type = "checkbox";
    box.id = "edge-pan-checkbox";
    box.checked = edgeOn();
    box.addEventListener("change", () => {
      try { localStorage.setItem(EDGE_KEY, box.checked ? "on" : "off"); } catch (err) { /* not saved this time */ }
    });
    label.append(box, " Move the camera when the mouse rests at the edge of the scene");
    row.appendChild(label);
    panel.insertBefore(row, panel.lastElementChild);
  });
})();
