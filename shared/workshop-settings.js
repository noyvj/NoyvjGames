/* The builder's workshop puzzles: display settings (text size, reduced motion, forest effects, high contrast, theme). Loaded in <head> with
 * data-game-id so it applies before first paint. Kept per device in localStorage, never in a save. Keys follow the site's pattern:
 * "<slug>-text-scale" and "<slug>-reduced-motion" (shared/site-settings.js). */
(function () {
  "use strict";
  var me = document.currentScript;
  var SLUG = me && me.getAttribute("data-game-id");
  var root = document.documentElement;
  var KEYS = { scale: SLUG + "-text-scale", motion: SLUG + "-reduced-motion", effects: SLUG + "-effects", contrast: SLUG + "-high-contrast" };

  function get(key) { try { return localStorage.getItem(key); } catch (e) { return null; } }
  function set(key, value) { try { localStorage.setItem(key, String(value)); } catch (e) { /* convenience only */ } }
  function remove(key) { try { localStorage.removeItem(key); } catch (e) { /* ignore */ } }
  function systemReduced() { try { return window.matchMedia("(prefers-reduced-motion: reduce)").matches; } catch (e) { return false; } }

  function readScale() {
    var value = parseFloat(get(KEYS.scale));
    return value >= 0.85 && value <= 1.5 ? value : 1;
  }
  function applyScale(value) {
    var v = Math.max(0.85, Math.min(1.5, Math.round(value * 100) / 100));
    root.style.setProperty("--text-scale", v);
    root.setAttribute("data-text-scale", v.toFixed(2));
    set(KEYS.scale, v);
    return v;
  }
  function motionNow() {
    var stored = get(KEYS.motion);
    return stored === "true" ? true : stored === "false" ? false : systemReduced();
  }
  function apply() {
    root.setAttribute("data-reduced-motion", String(motionNow()));
    root.setAttribute("data-effects", get(KEYS.effects) === "false" ? "off" : "on");
    root.setAttribute("data-high-contrast", String(get(KEYS.contrast) === "true"));
  }
  var scale = applyScale(readScale());
  apply();

  function init() {
    var $ = function (id) { return document.getElementById(id); };
    var boxes = { motion: $("reduced-motion-checkbox"), effects: $("effects-checkbox"), contrast: $("high-contrast-checkbox") };
    function sync() {
      apply();
      if (boxes.motion) boxes.motion.checked = motionNow();
      if (boxes.effects) boxes.effects.checked = get(KEYS.effects) !== "false";
      if (boxes.contrast) boxes.contrast.checked = get(KEYS.contrast) === "true";
    }
    Object.keys(boxes).forEach(function (name) {
      if (boxes[name]) boxes[name].addEventListener("change", function () { set(KEYS[name], boxes[name].checked); sync(); });
    });
    var toggle = $("settings-toggle-button"), panel = $("settings-panel");
    if (toggle && panel) toggle.addEventListener("click", function () {
      panel.hidden = !panel.hidden;
      toggle.setAttribute("aria-expanded", String(!panel.hidden));
    });
    function on(id, fn) { if ($(id)) $(id).addEventListener("click", fn); }
    on("text-size-decrease-button", function () { scale = applyScale(scale - 0.1); });
    on("text-size-increase-button", function () { scale = applyScale(scale + 0.1); });
    on("text-size-reset-button", function () { scale = applyScale(1); });
    on("display-reset-button", function () {
      scale = applyScale(1);
      remove(KEYS.motion); remove(KEYS.effects); remove(KEYS.contrast);
      sync();
    });
    var theme = $("theme-setting-button");
    function themeWords() {
      if (!theme || !window.NoyvjTheme) return;
      var light = window.NoyvjTheme.get() === "light";
      theme.textContent = light ? "Switch to the dark theme" : "Switch to the light theme";
      theme.setAttribute("aria-pressed", String(light));
    }
    if (theme) {
      theme.addEventListener("click", function () { if (window.NoyvjTheme) window.NoyvjTheme.toggle(); });
      document.addEventListener("noyvj-theme-change", themeWords);
      themeWords();
    }
    sync();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
