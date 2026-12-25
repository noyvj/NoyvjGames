/* Dead Reckoning, the phone layout's chart table (R4-DEMO-6): the chart fills a portrait screen and the plan is a bottom sheet that peeks
   up from under it. Tap or drag the sheet's handle to open it. "Page view" puts the ordinary scrolling page back, and the choice is
   remembered. The plan and result panels are only moved, never copied, so everything that drives them by id keeps working.
   R4-DEMO-9: a phone turned sideways shows the chart full screen, with the leg editor floating at one side (it has its own Undo and Sail)
   and the same sheet for the rest of the plan and the result.
   Loaded after app.js and leg-card.js. */
(function () {
  "use strict";
  var app = window.DeadReckoningApp;
  if (window.NOYVJ_LAYOUT === "pc") return;
  var PORTRAIT = window.matchMedia("(max-width: 640px) and (orientation: portrait)");
  var LANDSCAPE = window.matchMedia("(orientation: landscape) and (max-height: 500px)");
  var KEY = "dead-reckoning:phone-view";
  var root = document.documentElement;
  var $ = function (id) { return document.getElementById(id); };
  var viewButton = $("table-view-button"), chartTools = $("chart-tools");
  var pageWanted = false;
  try { pageWanted = localStorage.getItem(KEY) === "page"; } catch (e) { /* the chart table it is */ }
  var sheet = null, grip = null, body = null;
  var homes = [];                // where each panel came from
  var open = false;
  var tutorialOpen = false;      // the tutorial points into the plan, so the sheet is up while it runs

  var wasLand = false;
  function active() { return !pageWanted && (PORTRAIT.matches || LANDSCAPE.matches); }
  function fmt(n) { return String(Math.round(n * 10) / 10); }

  function build() {
    if (sheet) return;
    sheet = document.createElement("section");
    sheet.id = "plan-sheet";
    sheet.className = "plan-sheet";
    sheet.setAttribute("aria-label", "Plan sheet");
    grip = document.createElement("button");
    grip.type = "button";
    grip.id = "plan-sheet-grip";
    grip.setAttribute("aria-controls", "plan-sheet-body");
    body = document.createElement("div");
    body.id = "plan-sheet-body";
    body.className = "plan-sheet-body";
    sheet.appendChild(grip);
    sheet.appendChild(body);
    var startY = null, dragged = false;
    grip.addEventListener("pointerdown", function (e) { startY = e.clientY; dragged = false; try { grip.setPointerCapture(e.pointerId); } catch (x) { /* fine */ } });
    grip.addEventListener("pointerup", function (e) {
      if (startY === null) return;
      var dy = e.clientY - startY;
      startY = null;
      if (Math.abs(dy) > 25) { dragged = true; setOpen(dy < 0); }
    });
    grip.addEventListener("click", function () { if (dragged) { dragged = false; return; } setOpen(!open); });
    sheet.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && open && !e.defaultPrevented) { setOpen(false); grip.focus(); }
    });
  }

  function enter() {
    build();
    if (sheet.parentNode) return;
    $("game").appendChild(sheet);
    homes = ["planner-panel", "result-panel"].map(function (id) {
      var el = $(id), mark = document.createComment("plan-sheet:" + id);
      el.parentNode.insertBefore(mark, el);
      body.appendChild(el);
      return { el: el, mark: mark };
    });
  }

  function leave() {
    if (!sheet || !sheet.parentNode) return;
    homes.forEach(function (h) {
      h.mark.parentNode.insertBefore(h.el, h.mark);
      h.mark.remove();
    });
    homes = [];
    sheet.remove();
    open = false;
  }

  // The chart takes what the toolbar, the chart buttons, the sheet's handle, the Undo/Sail bar and the ad leave over.
  function measure() {
    if (!active()) return;
    var dock = $("sail-dock");
    var docked = dock && dock.classList.contains("mobile-docked") ? dock.offsetHeight : 0;
    var before = root.style.getPropertyValue("--table-chart");
    var top = $("chart-holder").getBoundingClientRect().top + window.scrollY;      // where the chart starts on the unscrolled page
    var height = Math.max(220, Math.floor(window.innerHeight - top - chartTools.offsetHeight - grip.offsetHeight - 50 - docked - 10)) + "px";
    root.style.setProperty("--sheet-bottom", (50 + docked) + "px");
    if (LANDSCAPE.matches) {                      // the chart is fixed full screen: the style sheet sizes it
      if (window.DeadReckoningView) window.DeadReckoningView.apply();
      return;
    }
    root.style.setProperty("--table-chart", height);
    if (before !== height && window.DeadReckoningView) window.DeadReckoningView.apply();
  }

  function summary(view) {
    if (!view || view.phase !== "plan") return "The passage: result and log";
    var t = view.totals;
    return "Your plan: " + t.legs + (t.legs === 1 ? " leg, " : " legs, ") + fmt(t.hours) + " of " + fmt(t.deadline) + " h";
  }

  function paint() {
    if (!sheet || !sheet.parentNode) return;
    var shown = open || tutorialOpen;
    body.hidden = !shown;
    sheet.classList.toggle("open", shown);
    grip.setAttribute("aria-expanded", String(shown));
    var text = (shown ? "▼ " : "▲ ") + summary(app.view());
    if (grip.textContent !== text) grip.textContent = text;
  }

  function setOpen(value) {
    open = value;
    if (open && window.DeadReckoningLegCard) window.DeadReckoningLegCard.close();
    paint();
  }

  function sync() {
    var on = active();
    var land = on && LANDSCAPE.matches;
    root.classList.toggle("chart-table", on);
    root.classList.toggle("chart-table-land", land);
    if (on) enter(); else leave();
    var view = app.view();
    viewButton.hidden = !(PORTRAIT.matches || LANDSCAPE.matches);
    viewButton.textContent = on ? "Page view" : "Chart table";
    if (on) { paint(); measure(); } else if (window.DeadReckoningView) window.DeadReckoningView.apply();
    if (view && window.DeadReckoningLegCard) {
      // turning the phone opens the floating editor; turning it back puts it away again
      if (land && !wasLand) { open = false; paint(); window.DeadReckoningLegCard.open(); window.scrollTo(0, 0); }
      else if (!land && wasLand) window.DeadReckoningLegCard.close();
      else window.DeadReckoningLegCard.render();
      wasLand = land;
    }
  }

  viewButton.addEventListener("click", function () {
    pageWanted = active();
    try { localStorage.setItem(KEY, pageWanted ? "page" : "table"); } catch (e) { /* this visit only */ }
    sync();
    window.scrollTo(0, 0);
  });
  $("leg-card-button").addEventListener("click", function () { if (open) setOpen(false); });

  new MutationObserver(function () {
    var overlay = $("tutorial-overlay");
    var showing = !!overlay && !overlay.hidden;
    if (showing !== tutorialOpen) { tutorialOpen = showing; paint(); }
  }).observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ["hidden"] });

  if (PORTRAIT.addEventListener) {
    PORTRAIT.addEventListener("change", sync);
    LANDSCAPE.addEventListener("change", sync);
  }
  $("leg-card-undo").addEventListener("click", function () { $("undo-button").click(); });
  $("leg-card-sail").addEventListener("click", function () { $("sail-button").click(); });
  window.addEventListener("resize", measure);
  // the Undo/Sail bar is moved to the foot of the screen after the engine starts, and buttons appear as the page wakes up
  if (window.ResizeObserver) {
    var watch = new ResizeObserver(function () { measure(); });
    watch.observe($("sail-dock"));
    watch.observe(chartTools);
  }
  app.onRender(function (view) {
    if ((!root.classList.contains("chart-table") && active()) || (view && root.classList.contains("chart-table-land") && !wasLand)) sync();
    $("leg-card-undo").disabled = !view.can_undo;
    paint();
    measure();
  });
  sync();
  window.DeadReckoningSheet = { open: function () { setOpen(true); }, close: function () { setOpen(false); }, sync: sync };
})();
