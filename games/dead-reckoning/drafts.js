/* Dead Reckoning, R4-DEMO-7: a plan being drafted on a chart is kept on this device (localStorage, per chart, newest 12 charts; never part
   of a save), so leaving a chart for another and coming back offers the legs again. The offer appears only when the chart opens with an
   empty plan; Resume refills the plan through the engine (every leg is cleaned there), Discard drops the draft. Plan mode on one-ship
   charts only. Loaded after app.js. */
(function () {
  "use strict";
  var app = window.DeadReckoningApp;
  var DRAFTS_KEY = "dead-reckoning:drafts";
  var DRAFTS_MAX = 12;
  var draftPrev = { chart: null, n: 0 };      // the previous render: a plan emptied during a visit is not offered back
  var draftHidden = null;                      // the chart whose offer was discarded or resumed in this visit
  var resuming = false;
  var $ = function (id) { return document.getElementById(id); };
  function setText(node, text) { if (node.textContent !== text) node.textContent = text; }
  function draftsGet() {
    try {
      var all = JSON.parse(localStorage.getItem(DRAFTS_KEY));
      return Array.isArray(all) ? all.filter(function (d) { return d && typeof d.chart === "string" && cleanDraftLegs(d.legs).length > 0; }) : [];
    } catch (e) { return []; }
  }
  function cleanDraftLegs(legs) {
    if (!Array.isArray(legs)) return [];
    return legs.slice(0, 30).filter(function (l) {
      return l && isFinite(l.heading) && isFinite(l.speed) && isFinite(l.hours) && typeof l.heading === "number" && typeof l.speed === "number" && typeof l.hours === "number";
    }).map(function (l) { return { heading: l.heading, speed: l.speed, hours: l.hours }; });
  }
  function draftFor(chartId) {
    var found = draftsGet().filter(function (d) { return d.chart === chartId; })[0];
    return found ? cleanDraftLegs(found.legs) : [];
  }
  function draftSet(chartId, legs) {
    var all = draftsGet().filter(function (d) { return d.chart !== chartId; });
    if (legs.length) all.unshift({ chart: chartId, legs: legs });
    try { localStorage.setItem(DRAFTS_KEY, JSON.stringify(all.slice(0, DRAFTS_MAX))); } catch (e) { /* convenience only */ }
  }
  function draftable(view) { return view && view.phase === "plan" && !view.fleet && view.chart.mode !== "watch"; }
  function renderDraft(view) {
    var box = $("draft-indicator");
    if (!draftable(view) || resuming) { box.hidden = true; return; }
    var id = view.chart.id;
    var n = view.legs.length;
    if (draftPrev.chart !== id) draftHidden = null;      // arriving on a chart: its offer is fresh again
    if (draftPrev.chart === id && draftPrev.n > 0 && n === 0) { draftSet(id, []); draftHidden = id; }      // the player emptied the plan
    draftPrev = { chart: id, n: n };
    if (n > 0) { draftSet(id, view.legs.map(function (l) { return { heading: l.heading, speed: l.speed, hours: l.hours }; })); box.hidden = true; return; }
    var draft = draftFor(id);
    if (!draft.length || draftHidden === id) { box.hidden = true; return; }
    setText($("draft-text"), "You left a plan of " + draft.length + " leg" + (draft.length === 1 ? "" : "s") + " on this chart.");
    box.hidden = false;
  }
  $("draft-resume-button").addEventListener("click", function () {
    var view = app.view();
    var id = view.chart.id;
    var draft = draftFor(id);
    if (!draft.length || view.legs.length) return;
    resuming = true;
    try {
      draft.forEach(function (l) { app.send({ action: "add_leg", heading: l.heading, speed: l.speed, hours: l.hours }); });
    } finally { resuming = false; }
    draftHidden = id;
    app.render();
  });
  $("draft-discard-button").addEventListener("click", function () {
    var id = app.view().chart.id;
    draftHidden = id;
    draftSet(id, []);
    $("draft-indicator").hidden = true;
  });
  app.onRender(renderDraft);
})();
