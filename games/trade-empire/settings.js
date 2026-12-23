/*
 * Trade Empire — settings panel: text-scale + reduce-motion.
 *
 * Site-wide goal (planning/TODO.md, origin A9): one panel per game
 * consolidating text-scale and animation/motion toggles (no sound
 * toggle -- this hub has no audio implemented anywhere yet, see
 * planning/LATER.md's "Standing question: what can you actually do
 * with audio?").
 *
 * Deliberately independent of Pyodide/game.py entirely -- same
 * "browser-level UI preference, not game/save state" pattern
 * Continuum's Phase 5 accessibility.js established first (see that
 * file and games/continuum/CLAUDE.md's Phase 5 build notes). This
 * script has no Python dependency and works even if Pyodide never
 * boots. Persisted to localStorage (per-browser, not per-save) since a
 * baked-in local display preference has no business riding a portable
 * save code -- the exact reasoning Continuum's own Milestone 16 (K15)
 * verification already confirmed for its own text-scale setting.
 *
 * Effects (J-31) is a second, gentler switch: it turns off only the optional
 * flourishes (sale sparks, the map's dock rings, the ribbon glow) by adding
 * `.effects-off` to <html>, which game.py's _effects_on() and style.css both
 * read. Reduce Motion implies it.
 *
 * Reduce-motion works by adding a `.reduce-motion` class to the root
 * <html> element; style.css's global override (search "Settings panel:
 * manual" in that file) forces every animation/transition already in
 * the page to be instantaneous while that class is present -- layered
 * on top of, not replacing, the existing per-animation
 * `@media (prefers-reduced-motion: reduce)` rules that already respect
 * the OS-level setting.
 */
(function () {
  "use strict";

  var TEXT_SCALE_KEY = "trade-empire-text-scale";
  var REDUCE_MOTION_KEY = "trade-empire-reduced-motion";
  var EFFECTS_OFF_KEY = "trade-empire-effects-off";
  var GHOST_OFF_KEY = "trade-empire-ghost-off";
  var MIN_SCALE = 0.85;
  var MAX_SCALE = 1.5;
  var STEP = 0.1;
  var DEFAULT_SCALE = 1.0;

  function readStoredScale() {
    try {
      var raw = window.localStorage.getItem(TEXT_SCALE_KEY);
      var value = parseFloat(raw);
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
    var clamped = Math.max(MIN_SCALE, Math.min(MAX_SCALE, value));
    document.documentElement.style.setProperty("--text-scale", clamped);
    document.documentElement.setAttribute("data-text-scale", clamped.toFixed(2));
    writeStoredScale(clamped);
    return clamped;
  }

  function readStoredMotion() {
    try {
      return window.localStorage.getItem(REDUCE_MOTION_KEY) === "true";
    } catch (e) {
      return false;
    }
  }

  function writeStoredMotion(value) {
    try {
      window.localStorage.setItem(REDUCE_MOTION_KEY, value ? "true" : "false");
    } catch (e) {
      // Same as above.
    }
  }

  function applyMotion(value) {
    document.documentElement.classList.toggle("reduce-motion", value);
    writeStoredMotion(value);
    return value;
  }

  function readStoredEffectsOff() {
    try {
      return window.localStorage.getItem(EFFECTS_OFF_KEY) === "true";
    } catch (e) {
      return false;
    }
  }

  function applyEffectsOff(value) {
    document.documentElement.classList.toggle("effects-off", value);
    try {
      window.localStorage.setItem(EFFECTS_OFF_KEY, value ? "true" : "false");
    } catch (e) {
      // Same as above.
    }
    return value;
  }

  // Z-3e5: the ghost of the best charter (the words under the ledger) is shown unless switched off; `.ghost-off` on <html>
  // hides it (style.css) and game.py's _ghost_on() reads it. Display preference only, never part of the save.
  function readStoredGhostOff() {
    try {
      return window.localStorage.getItem(GHOST_OFF_KEY) === "true";
    } catch (e) {
      return false;
    }
  }

  function applyGhostOff(value) {
    document.documentElement.classList.toggle("ghost-off", value);
    try {
      window.localStorage.setItem(GHOST_OFF_KEY, value ? "true" : "false");
    } catch (e) {
      // Same as above.
    }
    return value;
  }

  function init() {
    var scale = applyScale(readStoredScale());
    var reduced = applyMotion(readStoredMotion());
    var effectsOff = applyEffectsOff(readStoredEffectsOff());
    var ghostOff = applyGhostOff(readStoredGhostOff());

    var toggleButton = document.getElementById("settings-toggle-button");
    var panel = document.getElementById("settings-panel");
    var open = false;

    function updateToggleLabel() {
      if (!toggleButton) return;
      toggleButton.textContent = open ? "Hide Settings" : "⚙️ Settings";
    }

    if (toggleButton && panel) {
      updateToggleLabel();
      toggleButton.addEventListener("click", function () {
        open = !open;
        panel.hidden = !open;
        updateToggleLabel();
      });
    }

    var decreaseButton = document.getElementById("text-size-decrease-button");
    var increaseButton = document.getElementById("text-size-increase-button");
    var resetButton = document.getElementById("text-size-reset-button");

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

    var motionButton = document.getElementById("reduce-motion-toggle-button");

    function updateMotionLabel() {
      if (!motionButton) return;
      motionButton.textContent = "Reduce Motion: " + (reduced ? "On" : "Off");
      motionButton.classList.toggle("active", reduced);
    }

    if (motionButton) {
      updateMotionLabel();
      motionButton.addEventListener("click", function () {
        reduced = applyMotion(!reduced);
        updateMotionLabel();
      });
    }

    var effectsButton = document.getElementById("effects-toggle-button");

    function updateEffectsLabel() {
      if (!effectsButton) return;
      effectsButton.textContent = "Effects: " + (effectsOff ? "Off" : "On");
      effectsButton.classList.toggle("active", effectsOff);
      effectsButton.setAttribute("aria-pressed", effectsOff ? "true" : "false");
    }

    if (effectsButton) {
      updateEffectsLabel();
      effectsButton.addEventListener("click", function () {
        effectsOff = applyEffectsOff(!effectsOff);
        updateEffectsLabel();
      });
    }

    var ghostBox = document.getElementById("ghost-checkbox");
    if (ghostBox) {
      ghostBox.checked = !ghostOff;
      ghostBox.addEventListener("change", function () {
        ghostOff = applyGhostOff(!ghostBox.checked);
      });
    }

    var settingsResetButton = document.getElementById("settings-reset-button");
    if (settingsResetButton) {
      settingsResetButton.addEventListener("click", function () {
        scale = applyScale(DEFAULT_SCALE);
        reduced = applyMotion(false);
        effectsOff = applyEffectsOff(false);
        ghostOff = applyGhostOff(false);
        if (ghostBox) ghostBox.checked = true;
        updateMotionLabel();
        updateEffectsLabel();
      });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }

  window.TradeEmpireSettings = {
    applyScale: applyScale,
    applyMotion: applyMotion,
    applyEffectsOff: applyEffectsOff,
    MIN_SCALE: MIN_SCALE,
    MAX_SCALE: MAX_SCALE,
  };
})();

/*
 * FY-42 / J-30: a Blackout badge on the shared opening screen, added from this game's side (shared/opening-screen.js
 * is not edited). The screen appears before the Python engine has loaded a save, so what the badge says is remembered
 * in this browser from the live page: the Blackout button and the ledger's dark run stamp. Nothing is written until
 * the player has answered the opening screen, so the brand-new state drawn while it is still up cannot wipe the badge.
 */
(function () {
  "use strict";

  var KEY = "trade-empire:blackout";

  function read() {
    try {
      return JSON.parse(window.localStorage.getItem(KEY)) || {};
    } catch (e) {
      return {};
    }
  }

  function remember() {
    var button = document.getElementById("blackout-toggle-button");
    var stamp = document.getElementById("ledger-dark-display");
    try {
      window.localStorage.setItem(KEY, JSON.stringify({
        on: !!button && button.getAttribute("aria-pressed") === "true",
        stamp: !!stamp && stamp.textContent.indexOf("\u25d0") !== -1,
      }));
    } catch (e) {
      // No storage: there is simply no badge next time.
    }
    refresh();
  }

  function refresh() {
    var screen = document.getElementById("opening-screen");
    if (!screen) return;
    var state = read();
    var play = screen.querySelector('[data-action="continue"]');
    var words = [];
    // "Mode on" describes the game Continue or Resume goes back to, so it needs one of those buttons.
    if (state.on === true && play && !play.hidden) words.push("\u25d0 Blackout mode on");
    if (state.stamp === true) words.push("\u25d0 Dark run stamp earned");
    var badge = screen.querySelector(".trade-opening-badge");
    var text = words.join(" \u00b7 ");
    if (!text) {
      if (badge) badge.remove();
      return;
    }
    if (!badge) {
      var tagline = screen.querySelector(".opening-tagline");
      if (!tagline) return;
      badge = document.createElement("p");
      badge.className = "opening-sub trade-opening-badge";
      tagline.insertAdjacentElement("afterend", badge);
    }
    if (badge.textContent !== text) badge.textContent = text;
  }

  function init() {
    new MutationObserver(refresh).observe(document.body, { childList: true });
    refresh();
    var opening = window.NoyvjOpeningScreen;
    var answered = !opening;
    if (opening) opening.choice.then(function () { answered = true; });
    var observer = new MutationObserver(function () {
      if (answered) remember();
    });
    var button = document.getElementById("blackout-toggle-button");
    var stamp = document.getElementById("ledger-dark-display");
    if (button) observer.observe(button, { attributes: true, attributeFilter: ["aria-pressed"] });
    if (stamp) observer.observe(stamp, { childList: true, characterData: true, subtree: true });
  }

  // The opening screen script sits after this one, so wait for it to have run.
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () { window.setTimeout(init, 0); });
  } else {
    init();
  }
})();
