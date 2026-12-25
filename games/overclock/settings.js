/*
 * Overclock -- display and effect settings: text size, reduced motion, ring animation, glow, screen shake, high contrast, list view and theme.
 *
 * Works before the engine loads and keeps its values in localStorage as a per-device display choice. They are deliberately NOT part of get_state() /
 * load_state(): a save code travels between devices and one device's effect choices should not override another's.
 *
 * Every effect is a switch (html attributes the CSS reads). Reduced motion starts from the system's `prefers-reduced-motion` until the player chooses, and
 * while it is on nothing moves whatever the other switches say.
 */
(function () {
  "use strict";

  var PREFIX = "overclock-";
  var MIN_SCALE = 0.85, MAX_SCALE = 1.5, STEP = 0.1;
  var root = document.documentElement;
  // name -> [html attribute, checkbox id, default, value when on, value when off]
  var SWITCHES = {
    "animate": ["data-animate", "animate-checkbox", true, "on", "off"],
    "glow": ["data-glow", "glow-checkbox", true, "on", "off"],
    "shake": ["data-shake", "shake-checkbox", true, "on", "off"],
    "high-contrast": ["data-high-contrast", "high-contrast-checkbox", false, "true", "false"],
    "list-view": ["data-list-view", "list-view-checkbox", false, "on", "off"],
    "cockpit": ["data-cockpit", "cockpit-checkbox", false, "on", "off"],
    "fast-fights": ["data-fast", "fast-fights-checkbox", false, "on", "off"],
    "haptics": ["data-haptics", "haptics-checkbox", true, "on", "off"],
    "lock-in": ["data-lockin", "lock-in-checkbox", true, "on", "off"],
    "reduced-motion": ["data-reduced-motion", "reduced-motion-checkbox", null, "true", "false"]
  };

  function get(key) { try { return window.localStorage.getItem(PREFIX + key); } catch (e) { return null; } }
  function set(key, value) { try { window.localStorage.setItem(PREFIX + key, String(value)); } catch (e) { /* not worth breaking the control */ } }
  function remove(key) { try { window.localStorage.removeItem(PREFIX + key); } catch (e) { /* ignore */ } }
  function systemReduced() {
    try { return Boolean(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches); } catch (e) { return false; }
  }

  function value(name) {
    var stored = get(name);
    if (stored === "true") return true;
    if (stored === "false") return false;
    return SWITCHES[name][2] === null ? systemReduced() : SWITCHES[name][2];
  }
  function apply(name) {
    var s = SWITCHES[name], on = value(name);
    root.setAttribute(s[0], on ? s[3] : s[4]);
    return on;
  }
  function applyScale(number) {
    var clamped = Math.max(MIN_SCALE, Math.min(MAX_SCALE, Math.round(number * 100) / 100));
    root.style.setProperty("--text-scale", clamped);
    root.setAttribute("data-text-scale", clamped.toFixed(2));
    set("text-scale", clamped);
    return clamped;
  }
  function readScale() {
    var n = parseFloat(get("text-scale"));
    return !isNaN(n) && n >= MIN_SCALE && n <= MAX_SCALE ? n : 1;
  }

  var scale = applyScale(readScale());
  Object.keys(SWITCHES).forEach(apply);

  function init() {
    var $ = function (id) { return document.getElementById(id); };
    var panel = $("settings-panel"), toggle = $("settings-toggle-button");
    if (toggle && panel) toggle.addEventListener("click", function () {
      panel.hidden = !panel.hidden;
      toggle.setAttribute("aria-expanded", String(!panel.hidden));
    });
    function changed() { document.dispatchEvent(new Event("overclock-settings")); }     // some switches change what is drawn
    function syncBoxes() {
      Object.keys(SWITCHES).forEach(function (name) { var box = $(SWITCHES[name][1]); if (box) box.checked = apply(name); });
    }
    Object.keys(SWITCHES).forEach(function (name) {
      var box = $(SWITCHES[name][1]);
      if (box) box.addEventListener("change", function () { set(name, box.checked); apply(name); changed(); });
    });
    function click(id, handler) { var el = $(id); if (el) el.addEventListener("click", handler); }
    click("text-size-decrease-button", function () { scale = applyScale(scale - STEP); });
    click("text-size-increase-button", function () { scale = applyScale(scale + STEP); });
    click("text-size-reset-button", function () { scale = applyScale(1); });
    click("display-reset-button", function () {
      Object.keys(SWITCHES).forEach(remove);
      scale = applyScale(1);
      syncBoxes();
      changed();
    });
    var theme = $("theme-setting-button");
    function syncTheme() {
      if (!theme || !window.NoyvjTheme) return;
      var light = window.NoyvjTheme.get() === "light";
      theme.textContent = light ? "Dark theme" : "Light theme";
      theme.setAttribute("aria-pressed", String(light));
    }
    if (theme) {
      theme.addEventListener("click", function () { if (window.NoyvjTheme) window.NoyvjTheme.toggle(); });
      document.addEventListener("noyvj-theme-change", syncTheme);
      syncTheme();
    }
    syncBoxes();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
