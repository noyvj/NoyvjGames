// Tide's settings panel: text size and reduced motion. No Python needed, so it works even if the game never boots.
// Both are this browser's preferences (localStorage), never part of a save.
(function () {
  "use strict";

  const TEXT_SCALE_KEY = "tide-text-scale";
  const MOTION_KEY = "tide-reduced-motion";
  const MIN_SCALE = 0.85;
  const MAX_SCALE = 1.5;
  const STEP = 0.1;
  const DEFAULT_SCALE = 1.0;

  function readStoredScale() {
    try {
      const raw = window.localStorage.getItem(TEXT_SCALE_KEY);
      const value = parseFloat(raw);
      if (!isNaN(value) && value >= MIN_SCALE && value <= MAX_SCALE) {
        return value;
      }
    } catch (e) {
      // Storage can throw in a locked-down/private-browsing context --
      // fall back to the default rather than failing the whole page.
    }
    return DEFAULT_SCALE;
  }

  function writeStoredScale(value) {
    try {
      window.localStorage.setItem(TEXT_SCALE_KEY, String(value));
    } catch (e) {
      // Losing persistence isn't worth breaking the control for this load.
    }
  }

  function applyScale(value) {
    const clamped = Math.max(MIN_SCALE, Math.min(MAX_SCALE, value));
    document.documentElement.style.setProperty("--text-scale", clamped);
    document.documentElement.setAttribute("data-text-scale", clamped.toFixed(2));
    writeStoredScale(clamped);
    return clamped;
  }

  function readStoredMotion() {
    try {
      return window.localStorage.getItem(MOTION_KEY) === "true";
    } catch (e) {
      return false;
    }
  }

  function writeStoredMotion(value) {
    try {
      window.localStorage.setItem(MOTION_KEY, String(value));
    } catch (e) {
      // Same as above.
    }
  }

  function applyMotion(reduced) {
    document.documentElement.setAttribute("data-reduced-motion", reduced ? "true" : "false");
    writeStoredMotion(reduced);
    return reduced;
  }

  function init() {
    let scale = readStoredScale();
    applyScale(scale);
    let reduced = readStoredMotion();
    applyMotion(reduced);

    const panel = document.getElementById("settings-panel");
    const toggleButton = document.getElementById("settings-toggle-button");
    const decreaseButton = document.getElementById("text-size-decrease-button");
    const increaseButton = document.getElementById("text-size-increase-button");
    const resetButton = document.getElementById("text-size-reset-button");
    const motionCheckbox = document.getElementById("reduced-motion-checkbox");
    const quipCheckbox = document.getElementById("quips-mute-checkbox");
    if (quipCheckbox) {
      var QUIP_KEY = "tide-quips-muted";
      try { quipCheckbox.checked = window.localStorage.getItem(QUIP_KEY) === "true"; } catch (e) { quipCheckbox.checked = false; }
      quipCheckbox.addEventListener("change", function () {
        try { window.localStorage.setItem(QUIP_KEY, String(quipCheckbox.checked)); } catch (e) { /* not saved */ }
        var render = window.pyodide && window.pyodide.globals && window.pyodide.globals.get("render");
        if (quipCheckbox.checked) {
          var clear = window.pyodide && window.pyodide.globals && window.pyodide.globals.get("speak_quip");
          if (clear) clear();
        }
        if (render) render();
      });
    }
    const forecastCheckbox = document.getElementById("forecast-checkbox");
    if (forecastCheckbox) {
      var FORECAST_KEY = "tide-season-forecast";
      var forecastOn = true;
      try { forecastOn = window.localStorage.getItem(FORECAST_KEY) !== "off"; } catch (e) { forecastOn = true; }
      forecastCheckbox.checked = forecastOn;
      forecastCheckbox.addEventListener("change", function () {
        try { window.localStorage.setItem(FORECAST_KEY, forecastCheckbox.checked ? "on" : "off"); } catch (e) { /* not saved */ }
        var render = window.pyodide && window.pyodide.globals && window.pyodide.globals.get("render");
        if (render) render();
      });
    }
    const plainCheckbox = document.getElementById("plain-labels-checkbox");
    if (plainCheckbox) {
      var PLAIN_KEY = "tide-plain-labels";
      var plainOn = false;
      try { plainOn = window.localStorage.getItem(PLAIN_KEY) === "true"; } catch (e) { plainOn = false; }
      plainCheckbox.checked = plainOn;
      var applyPlainStatic = function (on) {
        document.querySelectorAll("[data-plain]").forEach(function (el) {
          if (el.dataset.original === undefined) el.dataset.original = el.textContent;
          el.textContent = on ? el.getAttribute("data-plain") : el.dataset.original;
        });
      };
      applyPlainStatic(plainOn);
      plainCheckbox.addEventListener("change", function () {
        try { window.localStorage.setItem(PLAIN_KEY, String(plainCheckbox.checked)); } catch (e) { /* not saved */ }
        applyPlainStatic(plainCheckbox.checked);
        var render = window.pyodide && window.pyodide.globals && window.pyodide.globals.get("render");
        if (render) render();
      });
    }

    if (motionCheckbox) {
      motionCheckbox.checked = reduced;
    }

    if (toggleButton && panel) {
      toggleButton.addEventListener("click", function () {
        panel.hidden = !panel.hidden;
      });
    }
    if (decreaseButton) {
      decreaseButton.addEventListener("click", function () {
        scale = applyScale(scale - STEP);
      });
    }
    if (increaseButton) {
      increaseButton.addEventListener("click", function () {
        scale = applyScale(scale + STEP);
      });
    }
    if (resetButton) {
      resetButton.addEventListener("click", function () {
        scale = applyScale(DEFAULT_SCALE);
      });
    }
    if (motionCheckbox) {
      motionCheckbox.addEventListener("change", function () {
        reduced = applyMotion(motionCheckbox.checked);
      });
    }

    const settingsResetButton = document.getElementById("settings-reset-button");
    if (settingsResetButton) {
      settingsResetButton.addEventListener("click", function () {
        scale = applyScale(DEFAULT_SCALE);
        reduced = applyMotion(false);
        if (motionCheckbox) {
          motionCheckbox.checked = false;
        }
        // GD-15 / GD-16 / D-13: the scene-effect switches are built and kept by tide_scene.py / tide_prefs.py.
        var sceneReset = window.pyodide && window.pyodide.globals && window.pyodide.globals.get("on_reset_scene_prefs");
        if (sceneReset) sceneReset();
        if (forecastCheckbox) {
          forecastCheckbox.checked = true;
          try { window.localStorage.setItem("tide-season-forecast", "on"); } catch (e) { /* not saved */ }
          var renderAgain = window.pyodide && window.pyodide.globals && window.pyodide.globals.get("render");
          if (renderAgain) renderAgain();
        }
      });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }

  window.TideSettings = { applyScale: applyScale, applyMotion: applyMotion, MIN_SCALE: MIN_SCALE, MAX_SCALE: MAX_SCALE };
})();
