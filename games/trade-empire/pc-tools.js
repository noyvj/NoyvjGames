/* Trade Empire, Desktop layout only (pc.html): the chart tools a mouse and keyboard add. Does nothing on the
   Classic page. */
(function () {
  "use strict";
  var ui = window.TradeUI, chart = window.TradeChart;
  if (window.NOYVJ_LAYOUT !== "pc" || !ui || !chart) return;

  function typing(target) {
    return target && (/^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName) || target.isContentEditable);
  }
  var keys = {}; // key letter -> function, for the single-key shortcuts below
  document.addEventListener("keydown", function (e) {
    if (e.ctrlKey || e.metaKey || e.altKey || typing(e.target)) return;
    var run = keys[e.key.toLowerCase()];
    if (run) { e.preventDefault(); run(); }
  });

  /* ---- R4-TEPC-1: the chart over the whole window ---- */
  var panel = document.getElementById("map-panel");
  var zoomGroup = panel && panel.querySelector(".te-zoom");
  if (!zoomGroup) return;
  var tools = ui.el("div", "te-tools", "te-tools");
  tools.setAttribute("role", "group");
  tools.setAttribute("aria-label", "Chart tools");
  zoomGroup.after(tools);
  function toolButton(id, label, act, pressed) {
    var holder = ui.el("span");
    holder.innerHTML = ui.button(label, act, {}, pressed === undefined ? "" : ' aria-pressed="' + pressed + '"');
    var button = holder.firstChild;
    button.id = id;
    tools.appendChild(button);
    return button;
  }

  var full = toolButton("te-full-button", "Full window (F)", "full", false);
  function setFull(on) {
    panel.classList.toggle("te-full", on);
    full.setAttribute("aria-pressed", String(on));
    chart.reset();
  }
  ui.actions.full = function () { setFull(!panel.classList.contains("te-full")); };
  keys.f = ui.actions.full;
  ui.escape.push(function () {
    if (!panel.classList.contains("te-full") || ui.sheetOpen() || ui.routeStart) return false;
    setFull(false);
    return true;
  });
})();
