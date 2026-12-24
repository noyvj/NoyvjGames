/*
 * Canopy phone features (R4-CAMO). Page-level only: no game state lives here; buttons here press the buttons the
 * game already wires up, or call a named Python function.
 */
(function () {
  "use strict";

  var grid = document.getElementById("plot-grid");
  if (!grid) return;

  function store(key, value) {
    try { window.localStorage.setItem(key, value); } catch (e) { /* storage off */ }
  }
  function stored(key) {
    try { return window.localStorage.getItem(key); } catch (e) { return null; }
  }

  // --- R4-CAMO-3: an optional light buzz for a good action ------------------------------------------------------
  var BUZZ_KEY = "canopy-buzz";

  function buzzSetting() {
    var panel = document.getElementById("settings-panel");
    if (!panel || typeof window.navigator.vibrate !== "function") return; // not supported: no setting, no buzz
    var row = document.createElement("div");
    row.className = "settings-row";
    row.innerHTML = '<label class="settings-checkbox-label" for="buzz-checkbox"><input type="checkbox" id="buzz-checkbox"> ' +
      "Buzz on good actions (a light phone buzz when you replant a plot or catch a golden seedling; off until you turn it on)</label>";
    var reset = document.getElementById("settings-reset-button");
    panel.insertBefore(row, reset ? reset.parentNode : null);
    var box = row.querySelector("input");
    box.checked = stored(BUZZ_KEY) === "true";
    box.addEventListener("change", function () {
      store(BUZZ_KEY, box.checked ? "true" : "false");
      if (box.checked) window.canopyBuzz();
    });
    if (reset) reset.addEventListener("click", function () { box.checked = false; store(BUZZ_KEY, "false"); });
  }

  // game.py calls this after a replant or a caught golden seedling.
  window.canopyBuzz = function () {
    if (stored(BUZZ_KEY) !== "true" || typeof window.navigator.vibrate !== "function") return;
    try { window.navigator.vibrate(25); } catch (e) { /* refused by the browser */ }
  };

  // --- R4-CAMO-4: scroll to the plot the game reopened on -------------------------------------------------------
  function showResumedPlot() {
    var fn = window.pyodide && window.pyodide.globals.get("resumed_plot");
    if (!fn) return false;
    var index = fn();
    var tile = typeof index === "number" ? document.getElementById("plot-" + index) : null;
    if (tile) tile.scrollIntoView({ block: "center", inline: "center" });
    return true;
  }
  var waitForEngine = window.setInterval(function () {
    if (showResumedPlot()) window.clearInterval(waitForEngine);
  }, 300);

  buzzSetting();
})();
