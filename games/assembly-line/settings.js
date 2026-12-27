/*
 * Assembly Line -- display settings: text size, reduced motion, high contrast, theme and the five effect switches (belts, ride, puff, wobble, stamp).
 *
 * Works before the engine loads and keeps its values in localStorage as a per-device display choice. They are deliberately NOT part of
 * get_state()/load_state(). Reduced motion starts from the system's `prefers-reduced-motion` until the player chooses; it also stills every effect.
 */
(function () {
  "use strict";

  var SCALE_KEY = "assembly-line-text-scale";
  var MOTION_KEY = "assembly-line-reduced-motion";
  var EFFECTS = ["belts", "ride", "puff", "wobble", "stamp"];
  var FOLLOW_KEY = "assembly-line-follow";
  var CONTRAST_KEY = "assembly-line-high-contrast";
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
  function applyEffect(name, on, remember) {
    root.setAttribute("data-fx-" + name, on ? "on" : "off");
    if (remember) set("assembly-line-fx-" + name, on);
    return on;
  }
  function applyContrast(on, remember) {
    root.setAttribute("data-high-contrast", on ? "true" : "false");
    if (remember) set(CONTRAST_KEY, on);
    return on;
  }

  var scale = applyScale(readScale());
  var reduced = applyMotion(motionChoice() === null ? systemPrefersReducedMotion() : motionChoice(), false);
  EFFECTS.forEach(function (name) { applyEffect(name, get("assembly-line-fx-" + name) !== "false", false); });
  var contrast = applyContrast(get(CONTRAST_KEY) === "true", false);

  function init() {
    var panel = document.getElementById("settings-panel");
    var toggle = document.getElementById("settings-toggle-button");
    var motionBox = document.getElementById("reduced-motion-checkbox");
    var contrastBox = document.getElementById("high-contrast-checkbox");
    var themeButton = document.getElementById("theme-setting-button");
    if (motionBox) motionBox.checked = reduced;
    if (contrastBox) contrastBox.checked = contrast;
    var followBox = document.getElementById("follow-checkbox");
    if (followBox) {
      followBox.checked = get(FOLLOW_KEY) !== "false";
      followBox.addEventListener("change", function () { set(FOLLOW_KEY, followBox.checked); });
    }
    EFFECTS.forEach(function (name) {
      var box = document.getElementById("fx-" + name + "-checkbox");
      if (!box) return;
      box.checked = root.getAttribute("data-fx-" + name) === "on";
      box.addEventListener("change", function () { applyEffect(name, box.checked, true); });
    });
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
      EFFECTS.forEach(function (name) {
        remove("assembly-line-fx-" + name);
        applyEffect(name, true, false);
        var box = document.getElementById("fx-" + name + "-checkbox");
        if (box) box.checked = true;
      });
      remove(CONTRAST_KEY);
      contrast = applyContrast(false, false);
      if (motionBox) motionBox.checked = reduced;
      if (contrastBox) contrastBox.checked = false;
      remove(FOLLOW_KEY);
      if (followBox) followBox.checked = true;
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();

  window.AssemblyLineSettings = { applyScale: applyScale, MIN_SCALE: MIN_SCALE, MAX_SCALE: MAX_SCALE };
})();
