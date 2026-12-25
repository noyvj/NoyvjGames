/* Continuum, phone layout -- R4-COMO-2: the camera presets as four large buttons along the bottom edge of the
 * full-screen scene, and a fifth, "My view", that goes back to the last view set by hand (drag or pinch).
 */
(function () {
  "use strict";
  if (window.NOYVJ_LAYOUT === "pc" || !window.ContinuumUI || !window.ContinuumScenePhone) return;
  const UI = window.ContinuumUI;
  const Scene = window.ContinuumScenePhone;
  const KEY = "continuum-phone-camera";
  const PRESETS = [["overview", "Overview", "\ud83d\udd2d"], ["closeup", "Close-up", "\ud83d\udd0d"],
    ["aerial", "Aerial", "\ud83d\udef0"], ["isometric", "Isometric", "\u25c7"]];
  let mine = null;
  let restoreButton = null;
  let before = "";

  try { mine = JSON.parse(localStorage.getItem(KEY) || "null"); } catch (err) { mine = null; }

  const snapshot = () => JSON.stringify(window.ContinuumScene.cameraState());

  function remember() {
    mine = window.ContinuumScene.cameraState();
    try { localStorage.setItem(KEY, JSON.stringify(mine)); } catch (err) { /* this visit only */ }
    if (restoreButton) restoreButton.disabled = false;
  }

  function build() {
    const stage = document.getElementById("visual-stage");
    const bar = UI.el("div", "cx-views");
    bar.id = "cx-views";
    bar.setAttribute("role", "group");
    bar.setAttribute("aria-label", "Camera views");
    const add = (label, icon, onClick) => {
      const b = UI.button("", onClick, "cx-view");
      const mark = UI.el("span", "cx-view-icon", icon);
      mark.setAttribute("aria-hidden", "true");
      b.append(mark, UI.el("span", null, label));
      bar.appendChild(b);
      return b;
    };
    PRESETS.forEach(([id, label, icon]) => { add(label, icon, () => window.ContinuumCamera.preset(id)).dataset.view = id; });
    restoreButton = add("My view", "\u2605", () => { if (mine) window.ContinuumCamera.restore(mine); });
    restoreButton.id = "cx-view-mine";
    restoreButton.disabled = !mine;
    bar.hidden = true;
    stage.appendChild(bar);

    // A view counts as "mine" when a drag or pinch on the scene changed it.
    const container = document.getElementById("visual3d-container");
    if (container) {
      container.addEventListener("pointerdown", () => { if (Scene.on() && !before) before = snapshot(); });
      window.addEventListener("pointerup", () => {
        if (!before) return;
        const was = before;
        before = "";
        setTimeout(() => { if (Scene.on() && snapshot() !== was) remember(); }, 0);
      });
    }
    const hide = (on) => { bar.hidden = !on || !!(window.ContinuumFlat && window.ContinuumFlat.on()); };
    Scene.onChange(hide);
    hide(Scene.on());
  }

  UI.ready(build);
})();
