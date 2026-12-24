/* Dead Reckoning view: glue only. The engine (game.py and its modules) holds every rule; this file draws what
   handle() returns and forwards what the player does. The only arithmetic here is cosmetic: turning a tap on the chart
   into chart coordinates, and pacing the playback of a track the engine already computed. */
(function () {
  "use strict";
  // The core engine, fetched at boot. The charts of chapters 2 to 7, the practice generator and the two-ship option are NOT here: they are
  // lazy packs (modules.json, shared/lazy-packs.js), fetched the first time they are needed. "../../shared/lazy_packs.py" is the loader's
  // few lines of Python (written to the file system under its own name).
  var ENGINE_MODULES = ["geom.py", "sim.py", "chartkit.py", "charts_open.py", "charts_index.py", "gen.py", "fleet.py", "info.py", "pars.py", "charts.py", "render.py", "solver.py", "state.py", "progress.py", "achievements.py", "fixes.py", "daily.py", "dr_replay.py", "../../shared/replay.py", "../../shared/lazy_packs.py"];
  var STORE_KEY = "dead-reckoning:state";

  var $ = function (id) { return document.getElementById(id); };
  var engine = null;   // { handle, getState, loadState, needs, settled }
  var view = null;
  var selected = 0;    // the leg the quick-turn buttons act on
  var measure = { held: false, from: null, skipClick: false };

  function lsGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function lsSet(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* convenience only */ } }

  // ---- accessibility helpers -----------------------------------------------------------------------
  // Live regions only announce when their text really changes, so assign through setText.
  function setText(node, text) { if (node.textContent !== text) node.textContent = text; }
  function announce(text) {
    var live = $("announce");
    live.textContent = "";
    setTimeout(function () { live.textContent = text; }, 40);
  }
  function el(tag, text, className) {
    var node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  }
  function reducedMotion() { return document.documentElement.getAttribute("data-reduced-motion") === "true"; }
  function fmt(n) { return String(Math.round(n * 100) / 100); }
  function stars(n) { return "★".repeat(n) + "☆".repeat(3 - n); }
  // A plan worth a confirm before it is thrown away: legs for the ship being edited, or (two-ship charts) for either ship.
  function hasPlan() {
    if (!view || view.phase !== "plan") return false;
    return view.legs.length > 0 || (!!view.fleet && view.fleet.ships.some(function (s) { return s.legs > 0; }));
  }

  // ---- leg undo bar (R4-DEMO-5) --------------------------------------------------------------------
  var legUndoSig = null;      // the plan right after a swipe removed a leg; the bar's Undo only applies while the plan is still exactly that
  function legsSignature() { return JSON.stringify([view.legs, view.fleet ? view.fleet.active : 0]); }
  function hideLegUndo() { legUndoSig = null; $("leg-undo-bar").hidden = true; }
  function syncLegUndo() { if (legUndoSig !== null && (view.phase !== "plan" || legsSignature() !== legUndoSig)) hideLegUndo(); }

  // ---- draft plans (R4-DEMO-7) -----------------------------------------------------------------------
  // A plan being drafted on a chart is kept on this device (localStorage, per chart, newest 12 charts; never part of a save), so leaving a
  // chart for another and coming back offers the legs again. The offer appears only when the chart opens with an empty plan; Resume refills
  // the plan through the engine (every leg is cleaned there), Discard drops the draft. Plan mode on one-ship charts only.
  var DRAFTS_KEY = "dead-reckoning:drafts";
  var DRAFTS_MAX = 12;
  var draftPrev = { chart: null, n: 0 };      // the previous render: a plan emptied during a visit is not offered back
  var draftHidden = null;                      // the chart whose offer was discarded or resumed in this visit
  var resuming = false;
  function draftsGet() {
    try {
      var all = JSON.parse(lsGet(DRAFTS_KEY));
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
    lsSet(DRAFTS_KEY, JSON.stringify(all.slice(0, DRAFTS_MAX)));
  }
  function draftable() { return view && view.phase === "plan" && !view.fleet && view.chart.mode !== "watch"; }
  function renderDraft() {
    var box = $("draft-indicator");
    if (!draftable() || resuming) { box.hidden = true; return; }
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
  function resumeDraft() {
    var id = view.chart.id;
    var draft = draftFor(id);
    if (!draft.length || view.legs.length) return;
    resuming = true;
    try {
      draft.forEach(function (l) { send({ action: "add_leg", heading: l.heading, speed: l.speed, hours: l.hours }); });
    } finally { resuming = false; }
    draftHidden = id;
    render();
  }
  function discardDraft() {
    draftHidden = view.chart.id;
    draftSet(view.chart.id, []);
    $("draft-indicator").hidden = true;
  }

  // ---- lazy content packs ----------------------------------------------------------------------------
  // The engine says which packs a request needs (engine.needs); the missing ones are fetched first, behind the loader's loading card, then
  // the request is sent. A pack that cannot be loaded changes nothing: the player keeps the screen, the plan and the save, and can retry.
  function needsOf(request) {
    try { return JSON.parse(engine.needs(JSON.stringify(request))); } catch (e) { return []; }
  }
  function withPacks(ids, go, failed) {
    var list = (ids || []).filter(Boolean);
    var loader = window.NoyvjPacks;
    var todo = loader && list.length ? loader.missing(list) : [];
    if (!todo.length) { go(); return; }
    loader.requires(todo).then(function () { go(); }, function () {
      showToast("That part of the game did not load, so nothing has changed. Open it again to retry.");
      if (failed) failed();
    });
  }
  function sendWithPacks(request) { withPacks(needsOf(request), function () { send(request); }); }
  function packKb(id) {
    var info = window.NoyvjPacks && window.NoyvjPacks.info ? window.NoyvjPacks.info(id) : null;
    return info && info.bytes ? " (about " + Math.max(1, Math.round(info.bytes / 1024)) + " KB)" : "";
  }

  // ---- the chart ---------------------------------------------------------------------------------
  // ---- chart picker and captain's log ----------------------------------------------------------------
  function renderPicker() {
    var body = $("picker-body");
    var sig = JSON.stringify(view.picker);
    if (body.dataset.signature === sig) return;
    body.dataset.signature = sig;
    body.textContent = "";
    view.picker.forEach(function (chapter, n) {
      var wrap = el("section", undefined, "picker-chapter");
      wrap.appendChild(el("h3", "Chapter " + (n + 1) + ": " + chapter.name + " (" + chapter.cleared + " of " + chapter.total + " cleared)"));
      wrap.appendChild(el("p", chapter.blurb, "note"));
      if (chapter.pack && !chapter.loaded && chapter.unlocked) {
        wrap.appendChild(el("p", "Loads when opened" + packKb(chapter.pack) + ".", "note pack-note"));
      }
      if (!chapter.unlocked) {
        wrap.appendChild(el("p", chapter.lock_text, "note"));
        body.appendChild(wrap);
        return;
      }
      var list = el("ul", undefined, "picker-list");
      chapter.charts.forEach(function (c, i) {
        var li = el("li");
        var b = el("button");
        b.type = "button";
        b.appendChild(document.createTextNode((i + 1) + ". " + c.name));
        b.appendChild(el("span", stars(c.stars), "mini-stars"));
        b.setAttribute("aria-label", c.name + ", " + c.stars + " of 3 stars" + (c.current ? ", open now" : ""));
        if (c.current) b.setAttribute("aria-current", "true");
        b.addEventListener("click", function () { openChart(c.id); });
        li.appendChild(b);
        list.appendChild(li);
      });
      wrap.appendChild(list);
      body.appendChild(wrap);
    });
  }

  function openChart(id) {
    function go() {
      var request = { action: "start", chart_id: id };
      withPacks(needsOf(request), function () {
        selected = 0;
        send(request);
        $("picker-panel").hidden = true;
        setToggle("picker-toggle-button", "picker-panel");
      });
    }
    if (hasPlan() && view.chart.id !== id && window.ConfirmDialog) {
      window.ConfirmDialog.ask({ id: "dead-reckoning-switch-chart", message: "Leave this chart? The plan you have here will be lost.", confirmLabel: "Open the other chart", onConfirm: go });
    } else go();
  }

  function renderPractice() {
    var box = $("practice-levels");
    var sig = JSON.stringify(view.practice_levels);
    if (box.dataset.signature !== sig) {
      box.dataset.signature = sig;
      box.textContent = "";
      view.practice_levels.forEach(function (lv) {
        var b = el("button");
        b.type = "button";
        b.appendChild(el("b", "Level " + lv.difficulty));
        b.appendChild(document.createTextNode(lv.name));
        b.setAttribute("aria-label", "New practice chart, level " + lv.difficulty + ": " + lv.name);
        b.addEventListener("click", function () { newPractice(lv.difficulty); });
        box.appendChild(b);
      });
    }
    var p = view.progress;
    setText($("progress-line"), "Campaign: " + p.cleared + " of " + p.total + " charts cleared, " + p.stars + " of " + p.stars_total + " stars. Practice charts sailed: " + p.practice_played +
      (p.best_error === null ? "." : ". Smallest final error so far: " + fmt(p.best_error) + " nm."));
    var info = view.chart.practice;
    $("practice-line").hidden = !info;
    if (info) setText($("practice-line"), "Practice, level " + info.difficulty + " (" + info.name + (info.two ? ", two ships" : "") + "). Code " + info.code + ": share it or type it in to replay this sea.");
  }

  function newPractice(difficulty, two) {
    if (two === undefined) two = $("practice-two-checkbox").checked;
    var go = function () {
      var request = { action: "practice", difficulty: difficulty, two: !!two, seed: Math.floor(Math.random() * 2000000000) };
      withPacks(needsOf(request), function () {
        selected = 0;
        send(request);
        $("picker-panel").hidden = true;
        setToggle("picker-toggle-button", "picker-panel");
      });
    };
    if (hasPlan() && window.ConfirmDialog) {
      window.ConfirmDialog.ask({ id: "dead-reckoning-switch-chart", message: "Leave this chart? The plan you have here will be lost.", confirmLabel: "Open a practice chart", onConfirm: go });
    } else go();
  }

  var toastTimer = 0;
  function showToast(text) {
    var toast = $("toast");
    toast.textContent = toast.textContent && toast.textContent.indexOf(text) === -1 ? toast.textContent + " " + text : text;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toast.textContent = ""; }, 7000);
  }

  function renderLog() {
    var holder = $("log-entries");
    holder.textContent = "";
    view.story.log.forEach(function (entry) {
      var wrap = el("article", undefined, "log-entry");
      wrap.appendChild(el("h3", entry.name));
      wrap.appendChild(el("p", entry.text, "log-line"));
      holder.appendChild(wrap);
    });
  }

  function setToggle(buttonId, panelId) { $(buttonId).setAttribute("aria-expanded", String(!$(panelId).hidden)); }
  function wirePanelToggle(buttonId, panelId) {
    $(buttonId).addEventListener("click", function () {
      $(panelId).hidden = !$(panelId).hidden;
      setToggle(buttonId, panelId);
    });
  }

  function renderChart() {
    var holder = $("chart-holder");
    if (holder.dataset.signature !== view.svg) {
      holder.innerHTML = view.svg;           // the engine's own markup: no player text goes in
      holder.dataset.signature = view.svg;
    }
    var list = $("chart-notes-list");
    list.textContent = "";
    view.notes.forEach(function (line) { list.appendChild(el("li", line)); });
    setText($("chart-title"), view.chart.name);
    setText($("chart-goal"), view.chart.goal);
    setText($("chart-intro"), view.story.intro);
  }

  // Convert client coordinates to chart nautical miles, or null if invalid.
  function chartXY(clientX, clientY) {
    if (!view || view.phase !== "plan") return null;
    var svg = $("dr-chart");
    if (!svg) return null;
    var ctm = svg.getScreenCTM();
    if (!ctm) return null;
    var pt = svg.createSVGPoint();
    pt.x = clientX;
    pt.y = clientY;
    var local = pt.matrixTransform(ctm.inverse());
    var f = view.frame;
    var x = (local.x - f.left) / f.s;
    var y = f.size - (local.y - f.top) / f.s;
    if (x < -0.5 || y < -0.5 || x > f.size + 0.5 || y > f.size + 0.5) return null;
    return { x: x, y: y };
  }

  // A tap on the chart marks the ruler's point. Converting the tap to nautical miles is the one bit of geometry the view does.
  function onChartTap(event) {
    if (measure.skipClick) { measure.skipClick = false; return; }
    if (!view || view.phase !== "plan") return;
    var svg = $("dr-chart");
    if (!svg || !svg.contains(event.target)) return;
    var ctm = svg.getScreenCTM();
    if (!ctm) return;
    var pt = svg.createSVGPoint();
    pt.x = event.clientX;
    pt.y = event.clientY;
    var local = pt.matrixTransform(ctm.inverse());
    var f = view.frame;
    var x = (local.x - f.left) / f.s;
    var y = f.size - (local.y - f.top) / f.s;
    if (x < -0.5 || y < -0.5 || x > f.size + 0.5 || y > f.size + 0.5) return;
    $("ruler").open = true;
    send({ action: "point", x: x, y: y });
  }

  // ---- the plan ----------------------------------------------------------------------------------
  function stepperField(i, field, label, value, min, max, step, unit) {
    var wrap = el("div", undefined, "field");
    var id = "leg-" + i + "-" + field;
    var lab = el("label", label + (unit ? " (" + unit + ")" : ""));
    lab.setAttribute("for", id);
    var box = el("span", undefined, "stepper");
    var down = el("button", "−");
    down.type = "button";
    down.setAttribute("aria-label", "Decrease " + label.toLowerCase() + " of leg " + (i + 1));
    var input = el("input");
    input.type = "number";
    input.id = id;
    input.min = min; input.max = max; input.step = step;
    input.inputMode = field === "heading" ? "numeric" : "decimal";
    input.dataset.field = field;
    input.dataset.leg = i;
    input.value = value;
    var up = el("button", "+");
    up.type = "button";
    up.setAttribute("aria-label", "Increase " + label.toLowerCase() + " of leg " + (i + 1));
    down.addEventListener("click", function () { selected = i; send({ action: "nudge", i: i, field: field, delta: -step }); });
    up.addEventListener("click", function () { selected = i; send({ action: "nudge", i: i, field: field, delta: step }); });
    input.addEventListener("change", function () {
      var v = parseFloat(input.value);
      if (isNaN(v)) { input.value = view.legs[i][field]; return; }
      var req = { action: "set_leg", i: i };
      req[field] = v;
      selected = i;
      send(req);
    });
    input.addEventListener("focus", function () { selected = i; markSelected(); });
    box.appendChild(down); box.appendChild(input); box.appendChild(up);
    wrap.appendChild(lab); wrap.appendChild(box);
    return wrap;
  }

  function markSelected() {
    Array.prototype.forEach.call($("legs-list").children, function (li, index) {
      li.classList.toggle("selected", index === selected);
      li.setAttribute("aria-current", index === selected ? "true" : "false");
    });
  }

  function renderLegs() {
    var list = $("legs-list");
    var n = view.legs.length;
    var sailed = view.sailed || 0;
    if (selected >= n) selected = Math.max(0, n - 1);
    if (selected < sailed) selected = Math.min(sailed, Math.max(0, n - 1));
    var sig = n + ":" + sailed + ":" + (view.fleet ? view.fleet.active : "");
    if (list.dataset.signature !== sig) {
      list.textContent = "";
      view.legs.forEach(function (leg, i) {
        var li = el("li", undefined, i < sailed ? "leg sailed" : "leg");
        var head = el("div", undefined, "leg-head");
        head.appendChild(el("span", String(i + 1), "leg-number"));
        if (i < sailed) {
          head.appendChild(el("strong", leg.speed === 0 ? "Watch " + (i + 1) + " (sailed): lay at anchor for " + fmt(leg.hours) + " h"
            : "Watch " + (i + 1) + " (sailed): steer " + String(leg.heading).padStart(3, "0") + " at " + fmt(leg.speed) + " kn for " + fmt(leg.hours) + " h"));
          li.appendChild(head);
          list.appendChild(li);
          return;
        }
        head.appendChild(el("strong", (view.fleet ? "Ship " + view.fleet.ships[view.fleet.active].tag + ", leg " : "Leg ") + (i + 1) + (leg.speed === 0 ? " (lying at anchor)" : "")));
        var rm = el("button", "Remove");
        rm.type = "button";
        rm.setAttribute("aria-label", "Remove leg " + (i + 1));
        rm.addEventListener("click", function () { send({ action: "remove_leg", i: i }); });
        head.appendChild(rm);
        li.appendChild(head);
        var fields = el("div", undefined, "leg-fields");
        fields.appendChild(stepperField(i, "heading", "Heading", leg.heading, 0, 359, 1, "degrees"));
        fields.appendChild(stepperField(i, "speed", "Speed (0 = at anchor)", leg.speed, 0, view.limits.speeds[1], 0.5, "knots"));
        fields.appendChild(stepperField(i, "hours", "Time", leg.hours, 0.5, view.limits.max_hours, 0.5, "hours"));
        li.appendChild(fields);
        li.addEventListener("click", function () { selected = i; markSelected(); });
        list.appendChild(li);
      });
      if (!n) list.appendChild(el("li", "No legs yet. Add one, or let a helper start you off.", "note"));
      list.dataset.signature = sig;
    }
    view.legs.forEach(function (leg, i) {
      if (i < sailed) return;
      ["heading", "speed", "hours"].forEach(function (field) {
        var input = $("leg-" + i + "-" + field);
        if (input && document.activeElement !== input && input.value !== String(leg[field])) input.value = leg[field];
      });
    });
    markSelected();
    $("turns").hidden = n <= sailed;
  }

  function renderPlanner() {
    var t = view.totals;
    setText($("total-legs"), String(t.legs));
    setText($("total-hours"), fmt(t.hours));
    setText($("deadline-hours"), fmt(t.deadline) + " h");
    $("total-hours").classList.toggle("over", t.over);
    setText($("total-distance"), fmt(t.distance));
    var who = view.fleet ? "Ship " + view.fleet.ships[view.fleet.active].tag + ": your" : "Your";
    var plot = t.legs
      ? who + " plot ends " + fmt(t.plot_miss) + " nm from " + (view.fleet ? "its" : "the") + " flag, after " + fmt(t.hours) + " hours" + (t.over ? " (over the deadline of " + fmt(t.deadline) + ")." : ".")
      : (view.fleet ? "Add a leg for Ship " + view.fleet.ships[view.fleet.active].tag + " to start plotting." : "Add a leg to start plotting.");
    setText($("plot-line"), plot);
    renderShips();
    $("allow-checkbox").checked = view.allow;
    renderLegs();
    var watching = view.chart.mode === "watch";
    var pending = t.legs - (view.sailed || 0);
    setEnabled("add-leg-button", t.legs < view.limits.max_legs && !(watching && pending > 0));
    setEnabled("add-wait-button", t.legs < view.limits.max_legs && !(watching && pending > 0));
    setEnabled("clear-button", pending > 0);
    setText($("sail-button"), watching ? "Sail this watch" : "Sail");
    setEnabled("sail-button", !watching || pending > 0);
    renderMode();
    renderWatch();
    setEnabled("undo-button", view.can_undo);
    // helpers
    var h = view.helpers;
    setEnabled("naive-flag-button", true);
    setEnabled("current-flag-button", h.current);
    setEnabled("current-point-button", h.current && !!view.point);
    setEnabled("naive-point-button", !!view.point);
    var note = "The naive helper steers straight at the target and ignores every current: a starting guess, not the answer.";
    if (!h.current_unlocked) note += " The helper that allows for the chart unlocks after you clear " + h.current_after + " charts.";
    else if (!h.current) note += " Switch on “Allow for the charted currents” to use the helper that allows for the chart.";
    var hard = level() === "hard";
    if (hard) {
      ["naive-flag-button", "current-flag-button", "naive-point-button", "current-point-button"].forEach(function (id) { setEnabled(id, false); });
      note = "Hard: the steering helpers are switched off, so every heading is your own. You can change the difficulty at any time.";
    }
    setText($("helper-note"), note);
    var tip = $("method-tip");
    tip.hidden = level() !== "easy";
    tip.textContent = tip.hidden ? "" : "Method: aim straight at the flag first, see where the water would carry you, then turn your heading against that drift and check the plot again.";
    // ruler
    var p = view.point;
    if (p) {
      if (document.activeElement !== $("point-x")) $("point-x").value = p.x;
      if (document.activeElement !== $("point-y")) $("point-y").value = p.y;
      setText($("ruler-readout"), "P is " + fmt(p.distance) + " nm away on a bearing of " + String(p.bearing).padStart(3, "0") + " degrees from where your plot ends.");
    } else {
      setText($("ruler-readout"), "No point marked.");
    }
  }

  // Two-ship charts: choose which ship the leg editor shows, and read both plans' totals and the plots' own closest approach.
  function renderShips() {
    var box = $("ship-box");
    var fl = view.fleet;
    box.hidden = !fl;
    $("legend-b").hidden = !fl;
    $("legend-approach").hidden = !fl;
    if (!fl) return;
    ["a", "b"].forEach(function (k, i) {
      var b = $("ship-" + k + "-button");
      var s = fl.ships[i];
      b.setAttribute("aria-pressed", String(fl.active === i));
      b.textContent = "Ship " + s.tag + " (" + s.legs + (s.legs === 1 ? " leg" : " legs") + ")";
      b.setAttribute("aria-label", "Plan Ship " + s.tag + ", " + s.legs + (s.legs === 1 ? " leg" : " legs") + ", " + fmt(s.hours) + " of " + fmt(s.deadline) + " hours");
    });
    setText($("ship-summary"), fl.ships.map(function (s) {
      return "Ship " + s.tag + ": " + fmt(s.hours) + " of " + fmt(s.deadline) + " h" + (s.over ? " (over)" : "") + ", plot " + fmt(s.plot_miss) + " nm from its flag.";
    }).join(" "));
    setText($("fleet-line"), fl.line + " " + fl.rule);
  }

  function renderMode() {
    var box = $("mode-box");
    var many = view.chart.modes.length > 1 && !(view.sailed > 0);
    box.hidden = !many;
    if (!many) return;
    var watching = view.chart.mode === "watch";
    $("mode-plan-button").setAttribute("aria-pressed", String(!watching));
    $("mode-watch-button").setAttribute("aria-pressed", String(watching));
    setText($("mode-note"), watching
      ? "Sail one leg at a time. After each watch, take a bearing and distance off any landmark in sight and plan the next from your corrected plot."
      : "Commit the whole course up front, then sail it. No fixes: the hardest, cleanest puzzle.");
  }

  function renderWatch() {
    var w = view.watch;
    $("watch-box").hidden = !w;
    if (!w) return;
    $("anchor-button").hidden = !w.can_anchor;
    var status;
    if (!w.sailed) status = "Plan the first watch, then sail it. Between watches you can take a fix if a landmark is in sight.";
    else {
      status = "After watch " + w.sailed + " you believe you are at " + fmt(w.believed[0]) + " east, " + fmt(w.believed[1]) + " north.";
      if (w.fog) status += " Fog: no landmark can be seen.";
      else if (!w.readings.length) status += " No landmark is in sight from here.";
    }
    setText($("watch-status"), status);
    setText($("watch-heading"), w.sailed ? "After watch " + w.sailed : "Before the first watch");
    var list = $("fix-list");
    list.textContent = "";
    w.readings.forEach(function (r) {
      var li = el("li", undefined, w.applied === r.id ? "applied" : "");
      li.appendChild(el("span", r.name + " (" + r.kind + "): bearing " + String(r.bearing).padStart(3, "0") + " degrees, " + fmt(r.range) +
        " nm off. Good to about " + r.bearing_err + " degrees and " + r.range_err_pct + " percent.", "reading"));
      var b = el("button", w.applied === r.id ? "Fix applied" : "Take this fix");
      b.type = "button";
      b.setAttribute("aria-label", (w.applied === r.id ? "Fix applied from " : "Take a fix from ") + r.name);
      b.addEventListener("click", function () { if (w.applied !== r.id) send({ action: "take_fix", landmark: r.id }); });
      li.appendChild(b);
      list.appendChild(li);
    });
    var log = $("watch-log");
    log.textContent = "";
    w.log.forEach(function (line) { log.appendChild(el("li", line)); });
  }

  function setEnabled(id, enabled) {
    var btn = $(id);
    if (enabled) btn.removeAttribute("aria-disabled"); else btn.setAttribute("aria-disabled", "true");
  }
  function isOff(btn) { return btn.disabled || btn.getAttribute("aria-disabled") === "true"; }
  function guard(id, handler) { $(id).addEventListener("click", function () { if (!isOff($(id))) handler(); }); }

  // ---- the passage: playback and the result card ---------------------------------------------------
  var playback = { key: null, raf: 0, index: 0, finished: false, times: [] };

  // The tracks to replay: Ship A's, and on a two-ship chart Ship B's too. Both run on the same clock; the scrub bar steps through the
  // hours at which either ship has a recorded point.
  function seriesOf(reveal) { return reveal.points2 ? [reveal.points, reveal.points2] : [reveal.points]; }
  function timesOf(reveal) {
    var seen = {};
    seriesOf(reveal).forEach(function (pts) { pts.forEach(function (p) { seen[Math.round(p[0] * 1000)] = p[0]; }); });
    return Object.keys(seen).map(function (k) { return seen[k]; }).sort(function (a, b) { return a - b; });
  }

  function showUpTo(index) {
    var times = playback.times;
    index = Math.max(0, Math.min(times.length - 1, index));
    playback.index = index;
    var t = times[index];
    seriesOf(view.reveal).forEach(function (pts, k) {
      var j = 0;
      while (j + 1 < pts.length && pts[j + 1][0] <= t + 1e-9) j++;
      var line = $(k ? "dr-true-track-2" : "dr-true-track");
      if (line) line.setAttribute("points", pts.slice(0, j + 1).map(function (p) { return p[1] + "," + p[2]; }).join(" "));
      var ship = $(k ? "dr-ship-2" : "dr-ship");
      if (ship) {
        var cur = pts[j], prev = pts[Math.max(0, j - 1)];
        var angle = j > 0 ? Math.atan2(cur[1] - prev[1], -(cur[2] - prev[2])) * 180 / Math.PI : 0;
        var shape = ship.firstElementChild;
        if (shape) shape.setAttribute("transform", "translate(" + cur[1] + "," + cur[2] + ") rotate(" + fmt(angle) + ")");
        var tag = ship.querySelector(".dr-ship-tag");
        if (tag) { tag.setAttribute("x", cur[1] + 9); tag.setAttribute("y", cur[2] - 9); }
      }
    });
    document.querySelectorAll(".dr-ribbon").forEach(function (r) { r.style.display = parseFloat(r.getAttribute("data-t")) <= t + 1e-9 ? "" : "none"; });
    document.querySelectorAll(".dr-approach-true").forEach(function (a) { a.style.display = parseFloat(a.getAttribute("data-t")) <= t + 1e-9 ? "" : "none"; });
    var range = $("scrub-range");
    range.value = index;
    var label = "Hour " + fmt(t) + " of " + fmt(view.reveal.hours);
    range.setAttribute("aria-valuetext", label);
    setText($("playback-time"), label);
    renderEvents(t);
    if (index >= times.length - 1) finishPlayback();
  }

  function renderEvents(t) {
    var list = $("event-list");
    list.textContent = "";
    var shown = view.reveal.events.filter(function (e) { return e.t <= t + 1e-9; });
    shown.forEach(function (e) { list.appendChild(el("li", e.text)); });
    if (!shown.length) list.appendChild(el("li", "Nothing to report yet.", "note"));
  }

  function finishPlayback() {
    if (playback.finished) return;
    playback.finished = true;
    cancelAnimationFrame(playback.raf);
    var r = view.reveal;
    $("playback").hidden = true;
    var card = $("result-card");
    card.hidden = false;
    card.classList.remove("fresh");
    void card.offsetWidth;
    card.classList.add("fresh");
    setText($("result-title"), r.title);
    setText($("result-stars"), stars(r.stars));
    $("result-stars").setAttribute("aria-label", r.stars_text);
    setText($("result-stars-text"), r.stars_text + (r.best_stars > r.stars ? " this time (your best here: " + r.best_stars + ")" : ""));
    var lines = $("result-lines");
    lines.textContent = "";
    r.lines.forEach(function (line) { lines.appendChild(el("li", line)); });
    var crit = $("result-criteria");
    crit.textContent = "";
    r.criteria.forEach(function (c) { crit.appendChild(el("li", c.text, c.ok ? "ok" : "no")); });
    renderEvents(Infinity);
    renderResultExtras();
    // R4-DEMO-4: a plot that ends within a nautical mile of where the ship really ended up is said in words (every screen) and felt as one short
    // buzz where the browser has one. The buzz follows Reduce motion and the Effects switch; a phone without one just shows the line.
    var near = r.forecast_error_nm != null && r.forecast_error_nm <= 1.0;
    var ind = $("dr-accuracy-indicator");
    ind.hidden = !near;
    setText(ind, near ? "Your plot ended within a mile of where the ship really ended up." : "");
    if (near && navigator.vibrate && !reducedMotion() && document.documentElement.getAttribute("data-effects") !== "off") {
      try { navigator.vibrate(60); } catch (e) { /* a buzz is only a bonus */ }
    }
    announce(r.title + ". " + r.stars_text + ". " + r.lines[0]);
  }

  function renderResultExtras() {
    var r = view.reveal;
    setText($("result-log"), r.log || "");
    $("next-chart-button").hidden = !r.next_chart;
    $("new-practice-button").hidden = !view.chart.practice;
    if (r.next_chart) setText($("next-chart-button"), "Next chart: " + r.next_chart.name);
    $("par-button").hidden = !(r.par && !r.par.shown);
    $("use-par-button").hidden = !(r.par && r.par.shown);
    $("par-box").hidden = !(r.par && r.par.shown);
    var parLines = $("par-lines");
    parLines.textContent = "";
    if (r.par && r.par.shown) r.par.lines.forEach(function (line) { parLines.appendChild(el("li", line)); });
  }

  function startPlayback() {
    var r = view.reveal;
    cancelAnimationFrame(playback.raf);
    playback.finished = false;
    var range = $("scrub-range");
    playback.times = timesOf(r);
    range.max = playback.times.length - 1;
    $("result-card").hidden = true;
    $("playback").hidden = false;
    if (reducedMotion() || playback.times.length < 2) { showUpTo(playback.times.length - 1); return; }
    showUpTo(0);
    var last = playback.times.length - 1;
    var seconds = Math.max(2.5, Math.min(7, r.hours * 0.8));
    var began = null;
    function frame(now) {
      if (began === null) began = now;
      var idx = Math.min(last, Math.floor((now - began) / (seconds * 1000) * last));
      if (idx !== playback.index) showUpTo(idx);
      if (playback.index < last) playback.raf = requestAnimationFrame(frame);
    }
    playback.raf = requestAnimationFrame(frame);
  }

  function renderResult() {
    var reveal = view.phase === "reveal";
    $("planner-panel").hidden = reveal;
    $("result-panel").hidden = !reveal;
    if (!reveal) { cancelAnimationFrame(playback.raf); playback.key = null; $("playback").hidden = true; return; }
    var key = JSON.stringify([view.chart.id, view.legs, view.legs2 || null]);
    if (playback.key !== key) {
      playback.key = key;
      startPlayback();
    } else if (playback.finished) renderResultExtras();
  }

  var knownEarned = null;
  function renderAchievements() {
    var list = $("achievements-list");
    list.textContent = "";
    var earnedNow = [];
    (view.achievements || []).forEach(function (a) {
      var li = el("li", undefined, a.earned ? "earned" : "");
      li.setAttribute("data-achievement-id", a.id);
      li.appendChild(el("span", a.earned ? "Earned" : "Not yet", "tick"));
      var name = el("strong", " " + a.label + " ");
      name.setAttribute("data-achievement-label", "");
      li.appendChild(name);
      li.appendChild(el("span", a.description));
      list.appendChild(li);
      if (a.earned) earnedNow.push(a.id);
    });
    $("achievements-toggle-button").textContent = "Achievements (" + earnedNow.length + "/" + (view.achievements || []).length + ")";
    if (knownEarned !== null) {
      earnedNow.filter(function (id) { return knownEarned.indexOf(id) === -1; }).forEach(function (id) {
        var a = view.achievements.filter(function (x) { return x.id === id; })[0];
        showToast("Achievement unlocked: " + a.label + ".");
      });
    }
    knownEarned = earnedNow;
  }

  // ---- about, what's new ---------------------------------------------------------------------------
  function renderInfo() {
    var info = view.info;
    if (!info || $("info-page-sources").dataset.drawn) return;
    $("info-page-sources").dataset.drawn = "1";
    $("info-page-framing").textContent = info.framing;
    var list = $("info-page-sources");
    list.textContent = "";
    info.facts.forEach(function (fact) {
      var item = el("li", undefined, "info-page-source");
      item.appendChild(el("strong", fact.heading));
      item.appendChild(el("p", fact.fact, "info-page-framing"));
      item.appendChild(el("p", fact.tie_in, "info-page-tie-in"));
      var link = el("a", fact.source.title);
      link.href = fact.source.url;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      var src = el("p", undefined, "info-page-source-note");
      src.appendChild(document.createTextNode("Source: "));
      src.appendChild(link);
      src.appendChild(document.createTextNode(", " + fact.source.publisher + ". Read on " + fact.source.date_read + "."));
      item.appendChild(src);
      list.appendChild(item);
    });
  }

  // The page sets window.CHANGELOG_JSON (the raw text of changelog.json) for shared/whats-new-banner.js, which shows a returning
  // player only what they have not seen; the panel below shows the whole history.
  function renderChangelog(entries) {
    var holder = $("changelog-entries");
    holder.textContent = "";
    entries.forEach(function (entry) {
      var row = el("article", undefined, "changelog-entry");
      row.appendChild(el("div", entry.date, "changelog-date"));
      row.appendChild(el("p", entry.entry, "changelog-text"));
      holder.appendChild(row);
    });
    $("changelog-toggle-button").textContent = "What's New (" + entries.length + ")";
  }
  function loadChangelog() {
    return fetch("changelog.json").then(function (r) { return r.text(); }).then(function (text) {
      window.CHANGELOG_JSON = text;
      var data = JSON.parse(text);
      var list = Array.isArray(data) ? data : (data && data.changelog) || [];
      renderChangelog(list.slice().sort(function (a, b) { return a.date < b.date ? 1 : -1; }));
    }).catch(function () { renderChangelog([]); });
  }

  var TUTORIAL_STEPS = [
    { title: "Welcome, navigator", text: "You know your speed, your heading and the time, and nothing else about where the ship is. Plot a course, sail it, then see how far the sea moved you from your estimate. Skip any time and reopen this from the Tutorial button." },
    { selector: "#chart-goal", title: "The goal", text: "Reach the flag, within its ring, before the deadline. The deadline is in hours of sailing, never real time: nothing here is timed. On a two-ship chart each ship has its own flag and deadline, and the two must stay at least a mile apart: choose which ship you are planning with the Ship A and Ship B buttons (keys 1 and 2)." },
    { selector: "#chart-holder", title: "The chart", text: "Hazards are hatched or dotted shapes with names. A stream is a dashed zone with an arrow and a range in knots; the truth lies somewhere in the range. Tap the chart to mark a point for the ruler." },
    { selector: "#planner-panel", title: "Your plan", text: "A plan is a list of legs: a heading in degrees, a speed in knots and a time in hours. The dashed line on the chart is your plot of where you think each leg takes you." },
    { selector: "#allow-checkbox", title: "Allow for the chart", text: "With this on, your plot adds the middle of every range the chart prints (streams, wind, compass error). Off, it is plain dead reckoning: heading, speed and time only." },
    { selector: "#naive-flag-button", title: "Helpers", text: "Steering straight at the flag ignores every current: a starting guess, not the answer. A second helper that allows for the chart unlocks after you clear three charts." },
    { selector: "#sail-button", title: "Sail", text: "Sail shows the real track as a solid line, with the gap to your plot marked each hour, and tells you exactly how the stars were earned. You may retry with the same plan and tune it." },
    { selector: "#picker-toggle-button", title: "Charts and practice", text: "Seven chapters of charts, the last with two ships to plan at once, and a practice mode that makes a fresh chart on demand (tick Two ships for a pair). A chapter opens once you have cleared four charts of the one before." },
    { selector: "#info-page-toggle-button", title: "About", text: "The real ideas behind the game, each with its source named. The game itself is a simplified game, not a simulator." },
    { title: "You are ready", text: "Fair weather. Take your time." },
  ];

  function mountCopyResult() {
    if (!window.NoyvjCopyResult || !$("result-copy")) return;
    window.NoyvjCopyResult.mountButton("#result-copy", {
      getResult: function () {
        var r = view && view.reveal;
        if (!r) return {};
        return {
          game: "Dead Reckoning",
          score: r.stars_text + " on " + view.chart.name,
          stats: [fmt(r.miss_nm) + " nm from the flag" + (r.approach ? " (the worse of two ships), closest approach " + fmt(r.approach.dist) + " nm" : ""),
            view.progress.cleared + " of " + view.progress.total + " charts cleared"]
        };
      }
    });
  }

  // QI-54: the shared hint ladder; revealing the answer counts as looking at the par plan
  var ladder = null;
  function wireHints() {
    if (window.NoyvjHints) ladder = window.NoyvjHints.mount("#hint-slot", {
      game: "dead-reckoning",
      getPuzzle: function () { return view && view.phase === "plan" ? view.ladder : null; },
      onReveal: function (rung) { if (rung === "answer") send({ action: "show_par" }); }
    });
  }

  // ---- render --------------------------------------------------------------------------------------
  function render() {
    renderChart();
    renderAchievements();
    renderInfo();
    renderPicker();
    renderPractice();
    if (window.DeadReckoningDaily) window.DeadReckoningDaily.render(view, sendWithPacks, function () { selected = 0; });
    renderLog();
    if (view.note) showToast(view.note);
    if (view.phase === "plan") renderPlanner();
    syncLegUndo();
    renderDraft();
    renderResult();
    if (ladder) ladder.refresh();
  }

  // ---- talking to the engine -----------------------------------------------------------------------
  function persist() {
    try {
      var proxy = engine.getState();
      var obj = proxy.toJs({ dict_converter: Object.fromEntries });
      if (proxy.destroy) proxy.destroy();
      lsSet(STORE_KEY, JSON.stringify(obj));
    } catch (e) { /* the save widget is the real save */ }
  }
  function level() { return window.NoyvjDifficulty ? window.NoyvjDifficulty.get("dead-reckoning") : "normal"; }
  function send(request) {
    request.easy = level() === "easy";      // AN-17: the one thing the engine needs to know about the difficulty
    if (window.DeadReckoningDaily) request.today = window.DeadReckoningDaily.today();      // the view passes the date in
    var result = JSON.parse(engine.handle(JSON.stringify(request)));
    if (result.error) { $("engine-status").textContent = "Something went wrong: " + result.error; return null; }
    $("engine-status").textContent = "";
    if (window.DeadReckoningReplay) window.DeadReckoningReplay.note(request, view, result);   // the run recorder (replay-panel.js)
    view = result;
    render();
    persist();
    return result;
  }

  // ---- controls ------------------------------------------------------------------------------------
  function trySail() {
    if (!view || view.phase !== "plan") return;
    var t = view.totals;
    var message = null;
    if (view.fleet) {
      var fl = view.fleet;
      var planned = fl.ships.reduce(function (n, s) { return n + s.legs; }, 0);
      var late = fl.ships.filter(function (s) { return s.over; });
      if (!planned) message = "Sail with no legs? Both ships will stay where they are.";
      else if (late.length) message = "Ship " + late.map(function (s) { return s.tag; }).join(" and Ship ") + " takes longer than its deadline. Sail anyway?";
      else if (fl.plot_closest && fl.plot_closest.too_close) message = "Your plots bring the ships inside the " + fmt(fl.separation) + " nm rule (" + fmt(fl.plot_closest.dist) + " nm at hour " + fmt(fl.plot_closest.t) + "), which costs a star. Sail anyway?";
      if (message && window.ConfirmDialog) {
        window.ConfirmDialog.ask({ id: "dead-reckoning-sail-late", message: message, confirmLabel: "Sail", onConfirm: function () { send({ action: "sail" }); } });
        return;
      }
      send({ action: "sail" });
      return;
    }
    if (view.chart.mode === "watch") { if (t.legs <= (view.sailed || 0)) return; if (t.over) message = "Your passage is over the " + fmt(t.deadline) + " hour deadline. Sail this watch anyway?"; }
    else if (!t.legs) message = "Sail with no legs? The ship will stay where she is.";
    else if (t.over && !message) message = "Your plan takes " + fmt(t.hours) + " hours, over the " + fmt(t.deadline) + " hour deadline. Sail anyway?";
    if (message && window.ConfirmDialog) {
      window.ConfirmDialog.ask({ id: t.legs ? "dead-reckoning-sail-late" : "dead-reckoning-sail-empty", message: message, confirmLabel: "Sail",
        onConfirm: function () { send({ action: "sail" }); } });
      return;
    }
    send({ action: "sail" });
  }

  var DIFF_TEXT = {
    easy: "The helper that allows for the chart works from your first chart, and a short method tip shows under the helpers.",
    normal: "The game as before: the helper that allows for the chart unlocks after three cleared charts.",
    hard: "Both steering helpers are off: you work out every heading yourself. The ruler and the par plan stay.",
  };
  function wireDifficulty() {
    if (!window.NoyvjDifficulty) return;
    var ui = window.NoyvjDifficulty.mount("#difficulty-slot", {
      game: "dead-reckoning", collapsible: true, descriptions: DIFF_TEXT,
      note: "Normal is the game as designed. Every chart, star and achievement is open at every level, and you can change your mind at any time.",
    });
    if (window.NOYVJ_LAYOUT === "pc" && ui) ui.element.querySelector("details").open = false;   // the Desktop page does not scroll
    window.NoyvjDifficulty.onChange(function (d) { if (d.game === "dead-reckoning" && engine && view) send({ action: "open" }); });
  }

  function wire() {
    wireDifficulty();
    wireHints();
    window.deadReckoningRefresh = function () { if (engine) send({ action: "open" }); };
    // Quick leg input (PC only)
    // R4-DEMO-5: swipe-legs.js reports a swipe; the leg is removed through the engine (undoable) and the bar offers Undo until the plan changes
    document.addEventListener("dead-reckoning-leg-swipe", function (e) {
      var i = e.detail && e.detail.index;
      if (!view || view.phase !== "plan" || typeof i !== "number" || i < (view.sailed || 0) || i >= view.legs.length) return;
      selected = Math.max(0, Math.min(i, view.legs.length - 2));
      if (!send({ action: "remove_leg", i: i })) return;
      legUndoSig = legsSignature();
      setText($("leg-undo-text"), "Leg " + (i + 1) + " removed.");
      $("leg-undo-bar").hidden = false;
    });
    guard("draft-resume-button", resumeDraft);
    guard("draft-discard-button", discardDraft);
    $("leg-undo-button").addEventListener("click", function () {
      var ok = legUndoSig !== null && legUndoSig === legsSignature() && view.can_undo;
      hideLegUndo();
      if (ok) send({ action: "undo" });
    });
    document.addEventListener("dead-reckoning-quick-leg", function (e) {
      var d = e.detail;
      if (!d || !view || view.phase !== "plan" || isOff($("add-leg-button"))) return;
      selected = view.legs.length;
      send({ action: "add_leg", heading: d.heading, speed: d.speed, hours: d.hours });
    });
    $("chart-holder").addEventListener("click", onChartTap);
    guard("add-leg-button", function () { selected = view.legs.length; send({ action: "add_leg" }); });
    guard("clear-button", function () { send({ action: "clear" }); });
    guard("add-wait-button", function () { selected = view.legs.length; send({ action: "add_wait" }); });
    guard("undo-button", function () { send({ action: "undo" }); });
    guard("sail-button", trySail);
    guard("naive-flag-button", function () { selected = view.legs.length; send({ action: "helper", kind: "naive", target: "flag" }); });
    guard("current-flag-button", function () { selected = view.legs.length; send({ action: "helper", kind: "current", target: "flag" }); });
    guard("naive-point-button", function () { selected = view.legs.length; send({ action: "helper", kind: "naive", target: "point" }); });
    guard("current-point-button", function () { selected = view.legs.length; send({ action: "helper", kind: "current", target: "point" }); });
    guard("point-set-button", function () {
      var x = parseFloat($("point-x").value), y = parseFloat($("point-y").value);
      if (!isNaN(x) && !isNaN(y)) send({ action: "point", x: x, y: y });
    });
    guard("point-clear-button", function () { send({ action: "clear_point" }); });
    $("allow-checkbox").addEventListener("change", function () { send({ action: "allow", value: $("allow-checkbox").checked }); });
    $("turns").addEventListener("click", function (e) {
      var b = e.target.closest("button[data-turn]");
      if (b && view.legs.length) send({ action: "nudge", i: selected, field: "heading", delta: parseInt(b.dataset.turn, 10) });
    });
    guard("anchor-button", function () {
      var go = function () { send({ action: "anchor" }); };
      if (window.ConfirmDialog) window.ConfirmDialog.ask({ id: "dead-reckoning-anchor", message: "Drop anchor here and end the passage? It will be scored from where the ship really is.", confirmLabel: "Drop anchor", onConfirm: go });
      else go();
    });
    guard("ship-a-button", function () { selected = 0; send({ action: "select_ship", ship: 0 }); });
    guard("ship-b-button", function () { selected = 0; send({ action: "select_ship", ship: 1 }); });
    guard("mode-plan-button", function () { send({ action: "set_mode", mode: "plan" }); });
    guard("mode-watch-button", function () { send({ action: "set_mode", mode: "watch" }); });
    guard("skip-button", function () { showUpTo(playback.times.length - 1); });
    $("scrub-range").addEventListener("input", function () {
      cancelAnimationFrame(playback.raf);
      showUpTo(parseInt($("scrub-range").value, 10));
    });
    guard("next-chart-button", function () { selected = 0; sendWithPacks({ action: "next_chart" }); });
    guard("new-practice-button", function () { newPractice(view.chart.practice.difficulty, !!view.chart.practice.two); });
    guard("practice-code-button", function () {
      var code = $("practice-code").value;
      if (!code.trim()) return;
      var request = { action: "practice", code: code };
      withPacks(needsOf(request), function () {
        selected = 0;
        send(request);
        if (!view.note) { $("picker-panel").hidden = true; setToggle("picker-toggle-button", "picker-panel"); }
      });
    });
    guard("par-button", function () { send({ action: "show_par" }); });
    guard("use-par-button", function () { selected = 0; send({ action: "use_par" }); });
    wirePanelToggle("picker-toggle-button", "picker-panel");
    wirePanelToggle("daily-toggle-button", "daily-panel");
    wirePanelToggle("log-toggle-button", "log-panel");
    wirePanelToggle("info-page-toggle-button", "info-page-panel");
    wirePanelToggle("changelog-toggle-button", "changelog-panel");
    wirePanelToggle("achievements-toggle-button", "achievements-panel");
    mountCopyResult();
    guard("retry-button", function () { send({ action: "retry" }); });
    guard("redo-button", function () { send({ action: "restart" }); });
    document.addEventListener("keydown", function(e) {
      if (e.key === "r" || e.key === "R") {
        if (!e.repeat && !e.ctrlKey && !e.altKey && !e.metaKey && !/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) {
          measure.held = true;
        }
      }
    });
    document.addEventListener("keyup", function(e) {
      if (e.key === "r" || e.key === "R") {
        measure.held = false;
      }
    });
    window.addEventListener("blur", function() { measure.held = false; measure.from = null; });   // a key released in another window must not leave R stuck on
    $("chart-holder").addEventListener("pointerdown", function(e) {
      if (measure.held && e.pointerType === "mouse" && e.button === 0) {
        var pt = chartXY(e.clientX, e.clientY);
        if (pt) { measure.from = pt; measure.skipClick = true; } else { measure.skipClick = false; }
      } else {
        measure.skipClick = false;
      }
    });
    document.addEventListener("pointermove", function(e) {
      if (measure.from) {
        var to = chartXY(e.clientX, e.clientY);
        if (to) {
          var dx = to.x - measure.from.x;
          var dy = to.y - measure.from.y;
          var dist = Math.round(Math.hypot(dx, dy) * 10) / 10;
          var bearing = Math.round((Math.atan2(dx, dy) * 180 / Math.PI + 360) % 360) % 360;
          setText($("measure-readout"), "Measure: " + dist + " nm on " + String(bearing).padStart(3, "0"));
        }
      }
    });
    document.addEventListener("pointerup", function() {
      measure.from = null;
    });
    document.addEventListener("keydown", onKey);
  }

  // Everything is reachable with Tab; these are speed-ups, and only fire when focus is not in a field or on a button.
  function onKey(e) {
    if (e.altKey || e.ctrlKey || e.metaKey || !view) return;
    var tag = e.target && e.target.tagName;
    if (/^(INPUT|TEXTAREA|SELECT|BUTTON|SUMMARY)$/.test(tag)) return;
    var key = e.key.toLowerCase();
    if (view.phase === "plan") {
      if (key === "s") { e.preventDefault(); trySail(); }
      else if (key === "z") { e.preventDefault(); if (view.can_undo) send({ action: "undo" }); }
      else if (view.fleet && (key === "1" || key === "2")) { e.preventDefault(); selected = 0; send({ action: "select_ship", ship: parseInt(key, 10) - 1 }); }
      else if (key === "a" || key === "enter") { e.preventDefault(); if (view.legs.length < view.limits.max_legs) { selected = view.legs.length; send({ action: "add_leg" }); } }
    }
  }

  function setBusy(busy) {
    ["add-leg-button", "clear-button", "undo-button", "sail-button", "naive-flag-button", "current-flag-button", "naive-point-button",
      "current-point-button", "point-set-button", "point-clear-button", "retry-button", "redo-button", "skip-button", "next-chart-button",
      "par-button", "use-par-button", "new-practice-button", "practice-code-button", "anchor-button", "add-wait-button", "mode-plan-button", "mode-watch-button",
      "ship-a-button", "ship-b-button"].forEach(function (id) { $(id).disabled = busy; });
  }

  async function boot() {
    setBusy(true);
    var changelog = loadChangelog();     // the panel and the what's-new banner do not need the engine
    var pyodide = await window.loadPyodide();
    for (var i = 0; i < ENGINE_MODULES.length; i++) {
      var source = await (await fetch(ENGINE_MODULES[i])).text();
      pyodide.FS.writeFile(ENGINE_MODULES[i].split("/").pop(), source, { encoding: "utf8" });
    }
    await pyodide.runPythonAsync(await (await fetch("game.py")).text());
    window.pyodide = pyodide;   // the shared save widget looks for it
    engine = { handle: pyodide.globals.get("handle"), getState: pyodide.globals.get("get_state"), loadState: pyodide.globals.get("load_state"),
      needs: pyodide.globals.get("needs"), settled: pyodide.globals.get("load_settled") };
    if (window.DeadReckoningReplay) window.DeadReckoningReplay.attach(pyodide, withPacks);   // FY-D4: the Replay panel's engine and pack loader
    var saved = lsGet(STORE_KEY);
    if (saved) {
      try { engine.loadState(pyodide.toPy(JSON.parse(saved))); } catch (e) { /* a bad save never blocks play */ }
    }
    // A saved plan on a lazy chapter waits for its pack; let that finish (or fail, leaving the save untouched) before the first screen.
    try { await engine.settled(); } catch (e) { /* the engine keeps the save either way */ }
    $("engine-status").textContent = "";
    setBusy(false);
    // A returning player's next chart may be in a lazy chapter: fetch it before the first screen (a new player's is in the core).
    await new Promise(function (resolve) { withPacks(needsOf({ action: "open" }), resolve, resolve); });
    send({ action: "open" });
    if (window.MobileHud) window.MobileHud.init([{ selector: "#total-hours", label: "Hours" }, { selector: "#total-legs", label: "Legs" }]);
    if (window.MobileDock) window.MobileDock.init("#sail-dock");
    await changelog;
    if (window.GameTutorial) window.GameTutorial.init(window.deadReckoningTutorialSteps ? window.deadReckoningTutorialSteps(TUTORIAL_STEPS) : TUTORIAL_STEPS, { gameId: "dead-reckoning" });
  }

  wire();
  boot().catch(function (err) {
    $("engine-status").textContent = "The chart table could not start (" + err + "). Reload to try again.";
  });
})();
