/*
 * Orbit Maths -- display settings: text size, reduced motion, the launch animation, glow on the lit panels, high contrast, theme.
 *
 * Works before the engine loads and, like every game's settings.js, keeps its values in localStorage as a per-device display choice. They are
 * deliberately NOT part of get_state()/load_state(): a save code travels between devices and a local accessibility choice should not override
 * another device's.
 *
 * Reduced motion starts from the system's `prefers-reduced-motion` until the player chooses. The launch animation and the glow each have their own
 * switch; motion is also off whenever reduced motion is on. The page's CSS reads the html attributes set here (data-reduced-motion, data-animate,
 * data-glow, data-high-contrast) and the text scale variable.
 */
(function () {
  "use strict";

  var SCALE_KEY = "orbit-maths-text-scale";
  var MOTION_KEY = "orbit-maths-reduced-motion";
  var ANIMATE_KEY = "orbit-maths-animate";
  var CONTRAST_KEY = "orbit-maths-high-contrast";
  var GLOW_KEY = "orbit-maths-glow";
  var MIN_SCALE = 0.85;
  var MAX_SCALE = 1.5;
  var STEP = 0.1;
  var DEFAULT_SCALE = 1.0;
  var root = document.documentElement;

  function get(key) {
    try { return window.localStorage.getItem(key); } catch (e) { return null; }
  }
  function set(key, value) {
    try { window.localStorage.setItem(key, String(value)); } catch (e) { /* not worth breaking the control */ }
  }
  function remove(key) {
    try { window.localStorage.removeItem(key); } catch (e) { /* ignore */ }
  }
  function systemPrefersReducedMotion() {
    try { return Boolean(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches); } catch (e) { return false; }
  }

  function readScale() {
    var value = parseFloat(get(SCALE_KEY));
    return !isNaN(value) && value >= MIN_SCALE && value <= MAX_SCALE ? value : DEFAULT_SCALE;
  }
  function applyScale(value) {
    var clamped = Math.max(MIN_SCALE, Math.min(MAX_SCALE, Math.round(value * 100) / 100));
    root.style.setProperty("--text-scale", clamped);
    root.setAttribute("data-text-scale", clamped.toFixed(2));
    set(SCALE_KEY, clamped);
    return clamped;
  }

  // A stored "true"/"false" is the player's choice; nothing stored means "follow the system".
  function motionChoice() {
    var stored = get(MOTION_KEY);
    return stored === "true" ? true : stored === "false" ? false : null;
  }
  function applyMotion(on, remember) {
    root.setAttribute("data-reduced-motion", on ? "true" : "false");
    if (remember) set(MOTION_KEY, on);
    return on;
  }
  function applyAnimate(on, remember) {
    root.setAttribute("data-animate", on ? "on" : "off");
    if (remember) set(ANIMATE_KEY, on);
    return on;
  }
  function applyContrast(on, remember) {
    root.setAttribute("data-high-contrast", on ? "true" : "false");
    if (remember) set(CONTRAST_KEY, on);
    return on;
  }

  function applyGlow(on, remember) {
    root.setAttribute("data-glow", on ? "on" : "off");
    if (remember) set(GLOW_KEY, on);
    return on;
  }

  var scale = applyScale(readScale());
  var glow = applyGlow(get(GLOW_KEY) !== "false", false);
  var reduced = applyMotion(motionChoice() === null ? systemPrefersReducedMotion() : motionChoice(), false);
  var animate = applyAnimate(get(ANIMATE_KEY) !== "false", false);
  var contrast = applyContrast(get(CONTRAST_KEY) === "true", false);

  function init() {
    var panel = document.getElementById("settings-panel");
    var toggle = document.getElementById("settings-toggle-button");
    var motionBox = document.getElementById("reduced-motion-checkbox");
    var animateBox = document.getElementById("animate-checkbox");
    var contrastBox = document.getElementById("high-contrast-checkbox");
    var glowBox = document.getElementById("glow-checkbox");
    if (glowBox) {
      glowBox.checked = glow;
      glowBox.addEventListener("change", function () { glow = applyGlow(glowBox.checked, true); });
    }
    var themeButton = document.getElementById("theme-setting-button");
    if (motionBox) motionBox.checked = reduced;
    if (animateBox) animateBox.checked = animate;
    if (contrastBox) contrastBox.checked = contrast;
    if (toggle && panel) {
      toggle.addEventListener("click", function () {
        panel.hidden = !panel.hidden;
        toggle.setAttribute("aria-expanded", String(!panel.hidden));
      });
    }
    function on(id, handler) {
      var el = document.getElementById(id);
      if (el) el.addEventListener("click", handler);
    }
    on("text-size-decrease-button", function () { scale = applyScale(scale - STEP); });
    on("text-size-increase-button", function () { scale = applyScale(scale + STEP); });
    on("text-size-reset-button", function () { scale = applyScale(DEFAULT_SCALE); });
    if (motionBox) motionBox.addEventListener("change", function () { reduced = applyMotion(motionBox.checked, true); });
    if (animateBox) animateBox.addEventListener("change", function () { animate = applyAnimate(animateBox.checked, true); });
    if (contrastBox) contrastBox.addEventListener("change", function () { contrast = applyContrast(contrastBox.checked, true); });

    function syncThemeButton() {
      if (!themeButton || !window.NoyvjTheme) return;
      var light = window.NoyvjTheme.get() === "light";
      themeButton.textContent = light ? "Switch to the dark theme" : "Switch to the light theme";
      themeButton.setAttribute("aria-pressed", String(light));
    }
    if (themeButton) {
      themeButton.addEventListener("click", function () { if (window.NoyvjTheme) window.NoyvjTheme.toggle(); });
      document.addEventListener("noyvj-theme-change", syncThemeButton);
      syncThemeButton();
    }

    on("display-reset-button", function () {
      scale = applyScale(DEFAULT_SCALE);
      remove(MOTION_KEY);
      reduced = applyMotion(systemPrefersReducedMotion(), false);
      remove(ANIMATE_KEY);
      animate = applyAnimate(true, false);
      remove(CONTRAST_KEY);
      contrast = applyContrast(false, false);
      remove(GLOW_KEY);
      glow = applyGlow(true, false);
      if (glowBox) glowBox.checked = true;
      if (motionBox) motionBox.checked = reduced;
      if (animateBox) animateBox.checked = true;
      if (contrastBox) contrastBox.checked = false;
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();

  window.OrbitMathsSettings = { applyScale: applyScale, MIN_SCALE: MIN_SCALE, MAX_SCALE: MAX_SCALE };
})();
