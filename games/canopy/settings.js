/*
 * Canopy — settings panel: text-scale + reduced-motion toggle.
 *
 * Deliberately independent of Pyodide entirely, same discipline Continuum's
 * Phase 5 accessibility.js already established (see games/continuum/
 * CLAUDE.md's Phase 5 build notes) -- this file has no Python dependency,
 * so the panel works even if game.py never boots, and it's wired up before
 * game.py's own <script> runs.
 *
 * Consolidates text-scale (A-/A/A+, same clamp/step shape as Continuum's
 * control) and a reduced-motion checkbox into one panel, per
 * planning/TODO.md's "per-game settings panel" site-wide goal (origin A9).
 * Deliberately NO sound toggle -- this hub has no audio system built
 * anywhere yet (see planning/LATER.md's "what can you actually do with
 * audio" standing question), so a sound control here would control
 * nothing real.
 *
 * Both settings are browser-level UI preferences, not game state -- same
 * category champ-de-mots' ACCENT_SENSITIVE toggle and Continuum's own
 * text-scale/view-mode settings already established for this hub (see
 * Continuum's K15 build note): persisted to localStorage so they survive a
 * reload, but deliberately never touching get_state()/load_state(), since
 * a save code is meant to be portable across devices/browsers and a local
 * browser's accessibility preference shouldn't silently override another
 * device's.
 */
// B30: purely decorative seasonal tint on the backdrop, keyed off the
// real calendar month (northern-hemisphere meteorological seasons). Only
// sets a data attribute; style.css does the tinting. Not game state.
(function () {
  try {
    const month = new Date().getMonth(); // 0 = January
    const season = month >= 2 && month <= 4 ? "spring" : month >= 5 && month <= 7 ? "summer" : month >= 8 && month <= 10 ? "autumn" : "winter";
    document.documentElement.setAttribute("data-season", season);
  } catch (err) {
    /* decorative only */
  }
})();

(function () {
  "use strict";

  const TEXT_SCALE_KEY = "canopy-text-scale";
  const MOTION_KEY = "canopy-reduced-motion";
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

  // B-8 / B-10 / B-26: three display options the game reads back from localStorage on every render
  // (game.py's ui_pref()), so they are per-browser like the two above and never part of a save.
  const PLOT_CONTRAST_KEY = "canopy-plot-contrast";
  const SOIL_OVERLAY_KEY = "canopy-soil-overlay";
  const COACH_KEY = "canopy-coach-hints"; // B-27: opt-in
  const SYNERGY_MARKS_OFF_KEY = "canopy-synergy-marks-off"; // GB-5: hides only the +link marks
  const SPRITES_OFF_KEY = "canopy-sprites-off"; // B-17: tile tree sprites are on unless this is "true"
  const COMMUNITY_KEY = "canopy-community-plot"; // GB-19: opt-in
  const REGROWTH_KEY = "canopy-natural-regrowth"; // R4-CA-3: off unless this is "true"
  const FOG_KEY = "canopy-forest-fog"; // R4-PC-7: off unless this is "true"
  const BLIGHT_OFF_KEY = "canopy-blight-off"; // GB-7: blight is on unless this is "true"
  const NUMBER_FORMAT_KEY = "canopy-number-format";
  const NUMBER_FORMATS = ["standard", "grouped", "compact", "precise"];
  const DEFAULT_NUMBER_FORMAT = "standard";

  function readFlag(key) {
    try {
      return window.localStorage.getItem(key) === "true";
    } catch (e) {
      return false;
    }
  }

  function writeStored(key, value) {
    try {
      window.localStorage.setItem(key, String(value));
    } catch (e) {
      // Losing persistence isn't worth breaking the control.
    }
  }

  function readNumberFormat() {
    try {
      const value = window.localStorage.getItem(NUMBER_FORMAT_KEY);
      return NUMBER_FORMATS.indexOf(value) >= 0 ? value : DEFAULT_NUMBER_FORMAT;
    } catch (e) {
      return DEFAULT_NUMBER_FORMAT;
    }
  }

  // Asks the game to redraw so a changed option shows at once instead of on the next tick.
  function refreshGame() {
    try {
      if (window.pyodide && window.pyodide.globals) {
        const render = window.pyodide.globals.get("render");
        if (render) render();
      }
    } catch (e) {
      // The game redraws every second anyway.
    }
  }

  function applyPlotContrast(on) {
    document.documentElement.setAttribute("data-plot-contrast", on ? "true" : "false");
    writeStored(PLOT_CONTRAST_KEY, on);
    refreshGame();
    return on;
  }

  function applySoilOverlay(on) {
    document.documentElement.setAttribute("data-soil-overlay", on ? "true" : "false");
    writeStored(SOIL_OVERLAY_KEY, on);
    refreshGame();
    return on;
  }

  // GB-13/15/16: the level modes' own animations (poacher shake, storm rain, spirit glow). Default on;
  // switching it off removes only the motion, the markers and text stay. Stored as "off" when off.
  const LEVEL_EFFECTS_KEY = "canopy-level-effects";

  function readLevelEffects() {
    try {
      return window.localStorage.getItem(LEVEL_EFFECTS_KEY) !== "off";
    } catch (e) {
      return true;
    }
  }

  function applyLevelEffects(on) {
    document.documentElement.setAttribute("data-level-effects", on ? "on" : "off");
    writeStored(LEVEL_EFFECTS_KEY, on ? "on" : "off");
    return on;
  }

  function applyNumberFormat(value) {
    const format = NUMBER_FORMATS.indexOf(value) >= 0 ? value : DEFAULT_NUMBER_FORMAT;
    writeStored(NUMBER_FORMAT_KEY, format);
    refreshGame();
    return format;
  }

  // AN-17 (shared/difficulty.js): the start choice maps onto what Canopy already has. Easy switches the Coach hints on,
  // Hard is the existing Forest ranger entry of the Difficulty menu (which starts a new forest, so a played one is
  // asked about first). Mounted once the engine is up, so there is always a real forest to look at.
  function watchDifficulty() {
    const api = window.NoyvjDifficulty;
    const select = document.getElementById("difficulty-select");
    if (!api || !select || !document.getElementById("difficulty-slot")) return;
    if (!window.pyodide || !window.pyodide.globals.get("get_state")) { setTimeout(watchDifficulty, 300); return; }

    function played() {
      const proxy = window.pyodide.globals.get("get_state")();
      const state = proxy.toJs({ dict_converter: Object.fromEntries });
      if (proxy.destroy) proxy.destroy();
      return state.total_income > 0 || state.forest_tick > 30 || (state.forest_log || []).length > 0;
    }
    function setSelect(value) {
      if (select.value === value) return;
      select.value = value;
      select.dispatchEvent(new Event("change"));
    }
    function setCoach(on) {
      const box = document.getElementById("coach-hints-checkbox");
      if (box && box.checked !== on) { box.checked = on; box.dispatchEvent(new Event("change")); }
    }
    function mirror() {   // the menu (or a loaded save) may say otherwise: the radio group shows what the forest is
      if (select.value === "ranger") api.set("canopy", "hard", { force: true });
      else if (api.get("canopy") === "hard") api.set("canopy", "normal", { force: true });
    }
    if (api.get("canopy") === "hard" && select.value !== "ranger" && !played()) setSelect("ranger");
    else mirror();

    const ui = api.mount("#difficulty-slot", {
      game: "canopy", collapsible: true,
      descriptions: {
        easy: "Coach hints are switched on in the Session Summary: short notes about what your forest is doing.",
        normal: "The game as designed.",
        hard: "Forest ranger: each clear harms the soil twice as much. It starts a new forest, and a forest you have played is asked about first.",
      },
      note: "Normal is the game as designed. Every achievement stays open there, and you can change your mind at any time.",
    });
    if (!ui) return;
    const details = ui.element.querySelector("details");
    if (window.NOYVJ_LAYOUT === "pc") details.open = false;   // the Desktop page does not scroll
    details.addEventListener("toggle", function () { if (details.open && api.has("canopy")) mirror(); });
    api.setGuard("canopy", function (next) {
      const resets = next && (next === "hard") !== (select.value === "ranger");
      if (!resets || !window.ConfirmDialog || !played()) return true;
      window.ConfirmDialog.ask({
        id: "canopy-difficulty-new-forest", allowSkip: false, confirmLabel: "Start a new forest",
        message: "Changing between Forest ranger and the other difficulties starts a new forest. Your current forest is lost unless you have saved it.",
        onConfirm: function () { api.set("canopy", next, { force: true }); },
      });
      return false;
    });
    api.onChange(function (d) {
      if (d.game !== "canopy") return;
      if (d.level === "easy" || d.previous === "easy") setCoach(d.level === "easy");
      if (d.level === "hard") setSelect("ranger");
      else if (select.value === "ranger") setSelect("normal");
    });
    select.addEventListener("change", function () {
      if (select.value === "ranger") api.set("canopy", "hard", { force: true });
      else if (api.get("canopy") === "hard") api.set("canopy", "normal", { force: true });
    });
  }

  function init() {
    watchDifficulty();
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

    if (motionCheckbox) {
      motionCheckbox.checked = reduced;
    }

    const contrastCheckbox = document.getElementById("plot-contrast-checkbox");
    const soilCheckbox = document.getElementById("soil-overlay-checkbox");
    const formatSelect = document.getElementById("number-format-select");
    document.documentElement.setAttribute("data-plot-contrast", readFlag(PLOT_CONTRAST_KEY) ? "true" : "false");
    document.documentElement.setAttribute("data-soil-overlay", readFlag(SOIL_OVERLAY_KEY) ? "true" : "false");
    if (contrastCheckbox) {
      contrastCheckbox.checked = readFlag(PLOT_CONTRAST_KEY);
      contrastCheckbox.addEventListener("change", function () {
        applyPlotContrast(contrastCheckbox.checked);
      });
    }
    if (soilCheckbox) {
      soilCheckbox.checked = readFlag(SOIL_OVERLAY_KEY);
      soilCheckbox.addEventListener("change", function () {
        applySoilOverlay(soilCheckbox.checked);
      });
    }
    const coachCheckbox = document.getElementById("coach-hints-checkbox");
    if (coachCheckbox) {
      coachCheckbox.checked = readFlag(COACH_KEY);
      coachCheckbox.addEventListener("change", function () {
        writeStored(COACH_KEY, coachCheckbox.checked);
        refreshGame();
      });
    }
    const synergyCheckbox = document.getElementById("synergy-marks-checkbox");
    if (synergyCheckbox) {
      synergyCheckbox.checked = !readFlag(SYNERGY_MARKS_OFF_KEY);
      synergyCheckbox.addEventListener("change", function () {
        writeStored(SYNERGY_MARKS_OFF_KEY, !synergyCheckbox.checked);
        refreshGame();
      });
    }
    const spritesCheckbox = document.getElementById("sprites-checkbox");
    if (spritesCheckbox) {
      spritesCheckbox.checked = !readFlag(SPRITES_OFF_KEY);
      spritesCheckbox.addEventListener("change", function () {
        writeStored(SPRITES_OFF_KEY, !spritesCheckbox.checked);
        refreshGame();
      });
    }
    const communityCheckbox = document.getElementById("community-plot-checkbox");
    if (communityCheckbox) {
      communityCheckbox.checked = readFlag(COMMUNITY_KEY);
      communityCheckbox.addEventListener("change", function () {
        writeStored(COMMUNITY_KEY, communityCheckbox.checked);
        refreshGame();
      });
    }
    const blightCheckbox = document.getElementById("blight-checkbox");
    if (blightCheckbox) {
      blightCheckbox.checked = !readFlag(BLIGHT_OFF_KEY);
      blightCheckbox.addEventListener("change", function () {
        writeStored(BLIGHT_OFF_KEY, !blightCheckbox.checked);
        refreshGame();
      });
    }
    const regrowthCheckbox = document.getElementById("regrowth-checkbox");
    if (regrowthCheckbox) {
      regrowthCheckbox.checked = readFlag(REGROWTH_KEY);
      regrowthCheckbox.addEventListener("change", function () {
        writeStored(REGROWTH_KEY, regrowthCheckbox.checked);
        refreshGame();
      });
    }
    const fogCheckbox = document.getElementById("forest-fog-checkbox");
    if (fogCheckbox) {
      fogCheckbox.checked = readFlag(FOG_KEY);
      fogCheckbox.addEventListener("change", function () {
        writeStored(FOG_KEY, fogCheckbox.checked);
        refreshGame();
      });
    }
    const levelEffectsCheckbox = document.getElementById("level-effects-checkbox");
    applyLevelEffects(readLevelEffects());
    if (levelEffectsCheckbox) {
      levelEffectsCheckbox.checked = readLevelEffects();
      levelEffectsCheckbox.addEventListener("change", function () {
        applyLevelEffects(levelEffectsCheckbox.checked);
      });
    }
    if (formatSelect) {
      formatSelect.value = readNumberFormat();
      formatSelect.addEventListener("change", function () {
        formatSelect.value = applyNumberFormat(formatSelect.value);
      });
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
        if (contrastCheckbox) contrastCheckbox.checked = false;
        if (soilCheckbox) soilCheckbox.checked = false;
        if (regrowthCheckbox) regrowthCheckbox.checked = false;
        writeStored(REGROWTH_KEY, false);
        if (fogCheckbox) fogCheckbox.checked = false;
        writeStored(FOG_KEY, false);
        if (levelEffectsCheckbox) levelEffectsCheckbox.checked = true;
        applyLevelEffects(true);
        if (formatSelect) formatSelect.value = DEFAULT_NUMBER_FORMAT;
        applyPlotContrast(false);
        applySoilOverlay(false);
        applyNumberFormat(DEFAULT_NUMBER_FORMAT);
      });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }

  window.CanopySettings = { applyScale: applyScale, applyMotion: applyMotion, applyPlotContrast: applyPlotContrast, applySoilOverlay: applySoilOverlay, applyLevelEffects: applyLevelEffects, applyNumberFormat: applyNumberFormat, MIN_SCALE: MIN_SCALE, MAX_SCALE: MAX_SCALE };
})();
