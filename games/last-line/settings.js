/*
 * Last Line -- display settings: text size, what the board shows (next way, forecast), replay effects, reduced motion, high contrast, theme.
 *
 * Works before the engine loads and keeps its values in localStorage as a per-device display choice. They are deliberately NOT part of
 * get_state()/load_state(): a save code travels between devices and a local accessibility choice should not override another device's.
 * The page reads them through LastLineSettings.get() (also reachable as LastLineApp.settings()).
 */
(function () {
  "use strict";

  var PREFIX = "last-line-";
  var MIN_SCALE = 0.85, MAX_SCALE = 1.5, STEP = 0.1, DEFAULT_SCALE = 1.0;
  var BOXES = [["route", "route-checkbox"], ["forecast", "forecast-checkbox"], ["replay", "replay-checkbox"], ["shots", "shots-checkbox"], ["animate", "animate-checkbox"]];
  var SPEEDS = [1, 2, 4];
  var root = document.documentElement;
  var values = { route: true, forecast: true, replay: true, shots: true, animate: true, numbers: false, speed: 1, contrast: false, reducedMotion: false };

  function get(key) { try { return window.localStorage.getItem(PREFIX + key); } catch (e) { return null; } }
  function set(key, value) { try { window.localStorage.setItem(PREFIX + key, String(value)); } catch (e) { /* not worth breaking the control */ } }
  function remove(key) { try { window.localStorage.removeItem(PREFIX + key); } catch (e) { /* ignore */ } }
  function systemMotion() { try { return Boolean(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches); } catch (e) { return false; } }

  function applyScale(value) {
    var v = Math.max(MIN_SCALE, Math.min(MAX_SCALE, Math.round(value * 100) / 100));
    root.style.setProperty("--text-scale", v);
    root.setAttribute("data-text-scale", v.toFixed(2));
    set("text-scale", v);
    return v;
  }
  function apply() {
    root.setAttribute("data-reduced-motion", values.reducedMotion ? "true" : "false");
    root.setAttribute("data-high-contrast", values.contrast ? "true" : "false");
  }
  function read() {
    BOXES.forEach(function (b) { values[b[0]] = get(b[0]) !== "false"; });
    values.contrast = get("contrast") === "true";
    values.numbers = get("numbers") === "true";
    var speed = parseInt(get("speed"), 10);
    values.speed = SPEEDS.indexOf(speed) >= 0 ? speed : 1;
    var motion = get("reduced-motion");
    values.reducedMotion = motion === "true" ? true : motion === "false" ? false : systemMotion();
    apply();
  }

  var scale = parseFloat(get("text-scale"));
  scale = applyScale(!isNaN(scale) && scale >= MIN_SCALE && scale <= MAX_SCALE ? scale : DEFAULT_SCALE);
  read();

  function changed() {
    apply();
    var A = window.LastLineApp;
    if (A && A.settingsChanged) A.settingsChanged();
  }

  function init() {
    var $ = function (id) { return document.getElementById(id); };
    var panel = $("settings-panel"), toggle = $("settings-toggle-button");
    var motionBox = $("reduced-motion-checkbox"), contrastBox = $("high-contrast-checkbox"), themeButton = $("theme-setting-button");
    function sync() {
      BOXES.forEach(function (b) { if ($(b[1])) $(b[1]).checked = values[b[0]]; });
      motionBox.checked = values.reducedMotion;
      contrastBox.checked = values.contrast;
      $("numbers-checkbox").checked = values.numbers;
      $("speed-select").value = String(values.speed);
    }
    sync();
    toggle.addEventListener("click", function () {
      panel.hidden = !panel.hidden;
      toggle.setAttribute("aria-expanded", String(!panel.hidden));
    });
    BOXES.forEach(function (b) {
      $(b[1]).addEventListener("change", function () { values[b[0]] = $(b[1]).checked; set(b[0], values[b[0]]); changed(); });
    });
    $("numbers-checkbox").addEventListener("change", function () { values.numbers = $("numbers-checkbox").checked; set("numbers", values.numbers); changed(); });
    $("speed-select").addEventListener("change", function () { values.speed = Number($("speed-select").value); set("speed", values.speed); changed(); });
    motionBox.addEventListener("change", function () { values.reducedMotion = motionBox.checked; set("reduced-motion", values.reducedMotion); changed(); });
    contrastBox.addEventListener("change", function () { values.contrast = contrastBox.checked; set("contrast", values.contrast); changed(); });
    $("text-size-decrease-button").addEventListener("click", function () { scale = applyScale(scale - STEP); });
    $("text-size-increase-button").addEventListener("click", function () { scale = applyScale(scale + STEP); });
    $("text-size-reset-button").addEventListener("click", function () { scale = applyScale(DEFAULT_SCALE); });
    function syncTheme() {
      if (!window.NoyvjTheme) return;
      var light = window.NoyvjTheme.get() === "light";
      themeButton.textContent = light ? "Switch to the dark theme" : "Switch to the light theme";
      themeButton.setAttribute("aria-pressed", String(light));
    }
    themeButton.addEventListener("click", function () { if (window.NoyvjTheme) window.NoyvjTheme.toggle(); });
    document.addEventListener("noyvj-theme-change", syncTheme);
    syncTheme();
    $("display-reset-button").addEventListener("click", function () {
      scale = applyScale(DEFAULT_SCALE);
      BOXES.forEach(function (b) { remove(b[0]); });
      remove("contrast");
      remove("numbers");
      remove("speed");
      remove("reduced-motion");
      read();
      sync();
      changed();
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();

  // The phone's fast-forward chip keeps its choice for the next wave, like the Replay starts at box.
  function setSpeed(value) {
    if (SPEEDS.indexOf(value) < 0) return;
    values.speed = value;
    set("speed", value);
    var select = document.getElementById("speed-select");
    if (select) select.value = String(value);
  }

  window.LastLineSettings = { get: function () { return values; }, setSpeed: setSpeed, applyScale: applyScale, MIN_SCALE: MIN_SCALE, MAX_SCALE: MAX_SCALE };
})();
