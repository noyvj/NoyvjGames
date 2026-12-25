// R4-THMO-6: overlay two regions on one chart with the gap shaded. Pinch two region graphs together (on the page, on
// the sideways board or in this sheet), or open "Compare two regions" and tap two thumbnails (they are ordinary
// buttons, so the keyboard works too). The chart is drawn by the game (thaw_graphs.py); nothing here changes anything.
(function () {
  "use strict";
  var comparison = document.getElementById("region-comparison");
  if (!comparison) return;
  var root = document.documentElement;
  var narrow = window.matchMedia("(max-width: 600px), (orientation: landscape) and (max-height: 520px)");
  var SURFACES = { graph: "a", "b-graph": "b", "c-graph": "c", "d-graph": "d" };
  var NAMES = { a: "Region A", b: "Region B", c: "Region C", d: "Region D" };
  var picked = [];
  var returnTo = null;

  function isPhone() {
    return narrow.matches && root.getAttribute("data-layout") !== "pc";
  }

  function make(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
  }

  var opener = make("button", "secondary compare-open-button", "⇆ Compare two regions");
  opener.type = "button";
  opener.id = "compare-regions-button";
  comparison.parentNode.insertBefore(opener, comparison);

  var sheet = make("div", "compare-sheet");
  sheet.id = "compare-sheet";
  sheet.hidden = true;
  sheet.setAttribute("role", "dialog");
  sheet.setAttribute("aria-modal", "true");
  sheet.setAttribute("aria-label", "Compare two regions");
  var close = make("button", "secondary", "Close");
  close.type = "button";
  close.id = "compare-close";
  var hint = make("p", "", "Tap two regions, or pinch two of them together.");
  var grid = make("div", "compare-picks");
  var chart = make("div", "compare-result");
  chart.id = "compare-result";
  chart.setAttribute("aria-live", "polite");
  [close, hint, grid, chart].forEach(function (node) { sheet.appendChild(node); });
  document.body.appendChild(sheet);

  function revealedD() {
    var panel = document.getElementById("worst-case-panel");
    return Boolean(panel && !panel.hidden);
  }

  function thumbnails() {
    grid.textContent = "";
    Object.keys(SURFACES).forEach(function (id) {
      var key = SURFACES[id];
      if (key === "d" && !revealedD()) return;
      var button = make("button", "compare-pick");
      button.type = "button";
      button.setAttribute("data-compare-key", key);
      button.setAttribute("aria-pressed", picked.indexOf(key) >= 0 ? "true" : "false");
      button.appendChild(make("span", "compare-pick-name", NAMES[key]));
      var svg = document.querySelector("#" + id + " svg");
      if (svg) {
        var copy = svg.cloneNode(true);
        ["id", "tabindex", "data-pts", "data-sel", "role", "aria-label"].forEach(function (name) { copy.removeAttribute(name); });
        copy.setAttribute("aria-hidden", "true");
        button.appendChild(copy);
      }
      button.addEventListener("click", function () {
        var at = picked.indexOf(key);
        if (at >= 0) picked.splice(at, 1);
        else picked = picked.concat(key).slice(-2);
        Array.prototype.forEach.call(grid.children, function (other) {
          other.setAttribute("aria-pressed", picked.indexOf(other.getAttribute("data-compare-key")) >= 0 ? "true" : "false");
        });
        draw();
      });
      grid.appendChild(button);
    });
  }

  function draw() {
    if (picked.length < 2 || !window.pyodide) {
      chart.textContent = picked.length === 1 ? NAMES[picked[0]] + " chosen. Pick one more." : "";
      return;
    }
    var pair = picked.slice().sort();
    chart.innerHTML = window.pyodide.globals.get("region_overlay_html")(pair[0], pair[1]);
    chart.scrollIntoView({ block: "nearest" });
  }

  function open(keys) {
    if (sheet.hidden) returnTo = document.activeElement;
    picked = keys || [];
    sheet.hidden = false;
    thumbnails();
    draw();
    close.focus({ preventScroll: true });
  }

  function shut() {
    if (sheet.hidden) return;
    sheet.hidden = true;
    if (returnTo && returnTo.focus) returnTo.focus({ preventScroll: true });
  }

  opener.addEventListener("click", function () { open([]); });
  close.addEventListener("click", shut);
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && !sheet.hidden) {
      event.preventDefault();
      event.stopImmediatePropagation();
      shut();
    }
  }, true);

  // --- the pinch ------------------------------------------------------------------------------------------------
  function surfaceKey(target) {
    if (!target || !target.closest) return "";
    var pick = target.closest("[data-compare-key]");
    if (pick) return pick.getAttribute("data-compare-key");
    var cell = target.closest(".landscape-cell");
    if (cell) return SURFACES[cell.getAttribute("data-graph")] || "";
    var graph = target.closest("#graph, #b-graph, #c-graph, #d-graph");
    return graph ? SURFACES[graph.id] : "";
  }

  function distance(touches) {
    return Math.hypot(touches[0].clientX - touches[1].clientX, touches[0].clientY - touches[1].clientY);
  }

  var pinch = null;
  document.addEventListener("touchstart", function (event) {
    pinch = null;
    if (!isPhone() || event.touches.length !== 2) return;
    var one = surfaceKey(event.touches[0].target);
    var two = surfaceKey(event.touches[1].target);
    if (one && two && one !== two) pinch = { keys: [one, two], from: distance(event.touches) };
  }, { passive: true });
  document.addEventListener("touchmove", function (event) {
    if (!pinch || event.touches.length !== 2) return;
    if (event.cancelable) event.preventDefault();   // the two fingers are comparing, not scrolling or zooming
    if (distance(event.touches) <= pinch.from - Math.min(48, pinch.from * 0.35)) {
      var keys = pinch.keys;
      pinch = null;
      open(keys);
    }
  }, { passive: false });
  ["touchend", "touchcancel"].forEach(function (name) {
    document.addEventListener(name, function () { pinch = null; }, { passive: true });
  });
})();
