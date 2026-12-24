/* Aftermath, Desktop page only (does nothing on the Classic page). Built on view-common.js. Everything here is a
   second way to reach the game's own buttons or a second look at its own numbers. */
(function () {
  "use strict";
  const V = window.AftermathViews;
  if (!V || !V.desktop) return;
  const parts = []; // each: { build(state) once, update(state) every redraw }
  let built = false;

  function start(state) {
    if (!built) {
      built = true;
      parts.forEach(function (p) { if (p.build) p.build(state); });
    }
    parts.forEach(function (p) { if (p.update) p.update(state); });
  }

  // ---- R4-AFPC-2: the hotkey bar -------------------------------------------------------------------------
  const KEYS = [
    { key: "1", label: "Invest Resilience", id: "resilience-invest-button" },
    { key: "2", label: "Invest Growth", id: "growth-invest-button" },
    { key: "Enter", label: "Face event", id: "resolve-event-button" },
    { key: "U", label: "Undo", id: "undo-allocation-button" },
  ];
  const keyButtons = {};

  function light(id) {
    const button = keyButtons[id];
    if (!button) return;
    button.classList.add("view-lit");
    window.clearTimeout(button.litTimer);
    button.litTimer = window.setTimeout(function () { button.classList.remove("view-lit"); }, 260);
  }

  parts.push({
    build: function () {
      const stage = V.byId("pc-stage");
      if (!stage) return;
      const bar = V.el("div");
      bar.id = "view-hotbar";
      bar.setAttribute("role", "group");
      bar.setAttribute("aria-label", "Hotkeys");
      KEYS.forEach(function (spec) {
        const button = V.button("view-key", undefined, function () { V.press(spec.id); });
        button.setAttribute("aria-keyshortcuts", spec.key);
        button.appendChild(V.el("kbd", "", spec.key));
        button.appendChild(V.el("span", "", spec.label));
        keyButtons[spec.id] = button;
        bar.appendChild(button);
        const original = V.byId(spec.id);
        if (original) original.addEventListener("click", function () { light(spec.id); });
      });
      stage.insertBefore(bar, V.byId("pc-hintbar"));
      // Capture phase: the button is still enabled here even if this press is the last one it can take.
      document.addEventListener("keydown", function (event) {
        if (event.ctrlKey || event.metaKey || event.altKey || V.typing(event.target) || V.blocked()) return;
        const backdrop = V.byId("pc-backdrop");
        if (backdrop && !backdrop.hidden) return;
        const spec = KEYS.find(function (s) { return s.key.toLowerCase() === String(event.key).toLowerCase(); });
        if (!spec) return;
        const original = V.byId(spec.id);
        if (original && !original.disabled && !original.hidden) light(spec.id);
      }, true);
    },
    update: function () {
      KEYS.forEach(function (spec) {
        const original = V.byId(spec.id);
        if (original && keyButtons[spec.id]) keyButtons[spec.id].disabled = original.disabled || original.hidden;
      });
    },
  });

  V.onUpdate(start);
})();
