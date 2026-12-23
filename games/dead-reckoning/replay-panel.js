/* Dead Reckoning: the run recorder and the read-only Replay panel (FY-D4, the shared replay format shared/replay.js).
 *
 * Recorder: after every request the engine ACCEPTED (app.js send() calls DeadReckoningReplay.note) the request is written in the
 * schema's whole-number form and appended to an in-memory record (seed = the chart id); when a passage is sailed the finished
 * record goes to ONE per-device slot, localStorage "dead-reckoning:last-run" (never in the save, validated again on read, capped).
 * A page that opens on a saved plan rebuilds its record from the view (single-ship plan mode only); the things a record cannot
 * carry (the par plan, a resumed Watch-by-watch passage or two-ship plan, a run over 120 moves) switch recording off for that chart
 * and the panel says why.
 *
 * Replay panel: built here (index.html holds the empty #replay-panel and its toolbar button; both are registered in pc-config.json for
 * the Desktop boot). A record (this run, the last finished run or a pasted REPLAY code) goes to the engine's replay_run(), which plays
 * it in a SANDBOX (dr_replay.py: a fresh player state, nothing saved, nothing sent), and the frames come back as chart SVG plus words.
 * This file never calls send() or persists anything, so a replay cannot change the save. Playing is a viewer control (a setTimeout
 * chain that is cleared on pause, at the end, on close and when the tab hides); with reduced motion on it never starts by itself. */
(function () {
  "use strict";
  var RP = window.NoyvjReplay;
  var $ = function (id) { return document.getElementById(id); };
  // The schema (the ORDER of actions is part of the code format). tests/test_replay.py checks it equals dr_replay.SCHEMA.
  var SCHEMA = {"game": "dead-reckoning", "actions": ["add_leg", "add_named", "add_wait", "nudge_heading", "nudge_speed", "nudge_hours", "remove_leg", "undo", "clear", "allow", "helper", "point", "clear_point", "sail", "set_mode", "take_fix", "anchor", "select_ship"], "args": {"add_named": ["h", "s", "t"], "nudge_heading": ["i", "d"], "nudge_speed": ["i", "d"], "nudge_hours": ["i", "d"], "remove_leg": ["i"], "allow": ["v"], "helper": ["k", "g"], "point": ["x", "y"], "set_mode": ["m"], "take_fix": ["k"], "select_ship": ["s"]}, "max_inputs": 120, "max_arg": 65535};
  var OFFSET = 1000;
  var LAST_RUN_KEY = "dead-reckoning:last-run";
  var recorder = RP ? RP.recorder({ schema: SCHEMA, storageKey: LAST_RUN_KEY }) : null;
  var blocked = "";           // why the chart in play cannot be recorded ("" = it can)
  var engine = null, withPacks = null;
  var panel = null, ui = {}, loaded = null, player = null;

  // ---- recorder -----------------------------------------------------------------------------
  function sig(v) {
    return JSON.stringify([v.phase, v.legs, v.allow, v.chart && v.chart.mode, v.sailed, v.point, v.totals && v.totals.hours,
      v.fleet && [v.fleet.active, v.fleet.ships.map(function (s) { return [s.legs, s.hours]; })]]);
  }
  function whole(x) { return typeof x === "number" && isFinite(x) && Math.floor(x) === x ? x : null; }
  function half(x) { return typeof x === "number" && isFinite(x) ? whole(x * 2) : null; }

  // The schema form of one engine request (null when a record cannot carry it).
  function toInput(req, before) {
    var a = req.action, same = ["add_wait", "remove_leg", "undo", "clear", "sail", "anchor", "clear_point"];
    if (same.indexOf(a) >= 0) return a === "remove_leg" ? { action: a, i: req.i } : { action: a };
    if (a === "add_leg") {
      if (req.heading === undefined) return { action: a };
      var s = half(req.speed), t = half(req.hours);
      return whole(req.heading) !== null && s !== null && t !== null ? { action: "add_named", h: req.heading, s: s, t: t } : null;
    }
    if (a === "nudge") {
      var d = req.field === "heading" ? whole(req.delta) : half(req.delta);
      return d === null || ["heading", "speed", "hours"].indexOf(req.field) < 0 ? null : { action: "nudge_" + req.field, i: req.i, d: d + OFFSET };
    }
    if (a === "allow") return { action: a, v: req.value === false ? 0 : 1 };
    if (a === "helper") return { action: a, k: req.kind === "current" ? 1 : 0, g: req.target === "point" ? 1 : 0 };
    if (a === "point") { var x = whole(Math.round(req.x * 10)), y = whole(Math.round(req.y * 10)); return x === null || y === null ? null : { action: a, x: x, y: y }; }
    if (a === "set_mode") return { action: a, m: req.mode === "watch" ? 1 : 0 };
    if (a === "select_ship") return { action: a, s: req.ship };
    if (a === "take_fix") {
      var list = before && before.watch ? before.watch.readings : [];
      var k = list.findIndex(function (r) { return r.id === req.landmark; });
      return k < 0 ? null : { action: a, k: k };
    }
    return null;
  }

  function resultOf(v) {
    var r = v.reveal;
    return r ? { won: !!r.arrived, score: Math.max(0, Math.min(3, r.stars | 0)), stats: [Math.max(0, Math.round(r.miss_nm * 10))] } : null;
  }

  // Start a record for the chart in view; a plan already on the board is written as inputs (single-ship plan mode only).
  function begin(v) {
    var inputs = [], why = "";
    var plan = (v.legs || []).length > 0 || v.phase === "reveal";
    if (plan && v.fleet) why = "A resumed two-ship plan cannot be recorded; start the chart again (Restart) to record it.";
    else if (plan && v.chart.mode === "watch") why = "A resumed Watch-by-watch passage cannot be recorded; start the chart again to record it.";
    else {
      if (v.allow === false) inputs.push({ action: "allow", v: 0 });
      (v.legs || []).forEach(function (l) { inputs.push({ action: "add_named", h: l.heading, s: Math.round(l.speed * 2), t: Math.round(l.hours * 2) }); });
      if (v.phase === "reveal") inputs.push({ action: "sail" });
    }
    blocked = why;
    var ok = recorder.begin({ seed: v.chart.id, mode: v.chart.mode, inputs: why ? [] : inputs, result: null });
    if (!ok) blocked = blocked || "This chart cannot be recorded.";
    var cur = recorder.current(), res = resultOf(v);
    if (ok && !why && res && cur && !cur.result) recorder.finish(res);
  }

  var FRESH = ["start", "practice", "start_daily", "next_chart", "reset", "retry", "restart"];

  function note(req, before, after) {
    if (!recorder || !req || !after || !after.chart) return;
    var a = req.action, cur = recorder.current();
    if (a === "use_par" || a === "show_par") { blocked = "This run used the par plan, which a replay code does not carry."; sync(); return; }
    if (FRESH.indexOf(a) >= 0 || a === "open" || !cur || cur.seed !== after.chart.id) {
      if (FRESH.indexOf(a) >= 0 || !cur || cur.seed !== after.chart.id) begin(after);
    } else if (!blocked && before && sig(before) !== sig(after)) {
      var one = toInput(req, before);
      if (one === null || !recorder.add(one)) blocked = "This run has a move a replay code cannot carry, or is longer than 120 moves.";
      cur = recorder.current();
      if (!blocked && cur && !cur.result && resultOf(after)) recorder.finish(resultOf(after));
    }
    sync();
  }

  // ---- the panel ----------------------------------------------------------------------------
  function el(tag, className, text) {
    var n = document.createElement(tag);
    if (className) n.className = className;
    if (text !== undefined) n.textContent = text;
    return n;
  }
  function button(id, text, label) {
    var b = el("button", "secondary", text);
    b.type = "button"; b.id = id;
    if (label) b.setAttribute("aria-label", label);
    return b;
  }

  function build() {
    var toggle = $("replay-toggle-button");
    panel = $("replay-panel");
    if (!RP || !toggle || !panel) return;
    var heading = el("h2", "", "Replay");
    heading.id = "replay-heading";
    panel.appendChild(heading);
    panel.appendChild(el("p", "note", "Watch a passage play back move by move. Replays are read-only: they never change your save, charts or stars and send nothing anywhere. A replay code in a bug report lets anyone see the same chart and moves."));
    var sources = el("div", "replay-row");
    ui.thisRun = button("replay-this-button", "Watch this run");
    ui.lastRun = button("replay-last-button", "Watch my last sailed run");
    ui.make = button("replay-make-button", "Copy code for this run");
    [ui.thisRun, ui.lastRun, ui.make].forEach(function (b) { sources.appendChild(b); });
    panel.appendChild(sources);
    var paste = el("div", "replay-row");
    ui.code = document.createElement("input");
    ui.code.type = "text"; ui.code.id = "replay-code"; ui.code.maxLength = 1000; ui.code.autocomplete = "off"; ui.code.spellcheck = false;
    ui.code.placeholder = "REPLAY-DEADRECKONIN-..."; ui.code.setAttribute("aria-label", "Replay code");
    ui.load = button("replay-load-button", "Watch code");
    paste.appendChild(ui.code); paste.appendChild(ui.load);
    panel.appendChild(paste);
    ui.status = el("p", "note");
    ui.status.id = "replay-status"; ui.status.setAttribute("role", "status");
    panel.appendChild(ui.status);

    ui.stage = el("div", "replay-stage");
    ui.stage.id = "replay-stage"; ui.stage.tabIndex = 0; ui.stage.hidden = true;
    ui.stage.setAttribute("role", "group");
    ui.stage.setAttribute("aria-label", "Replay player. Space plays or pauses, the left and right arrow keys step.");
    ui.title = el("p", "replay-title"); ui.title.id = "replay-title";
    ui.chart = el("div", "replay-chart"); ui.chart.id = "replay-chart";
    ui.chart.setAttribute("role", "img"); ui.chart.setAttribute("aria-label", "The chart at this step");
    ui.step = el("p", "replay-step"); ui.step.id = "replay-step-text"; ui.step.setAttribute("aria-live", "polite");
    ui.plan = el("ol", "replay-plan"); ui.plan.id = "replay-plan";
    ui.reveal = el("p", "replay-reveal"); ui.reveal.id = "replay-reveal";
    var controls = el("div", "replay-row");
    ui.prev = button("replay-prev-button", "◀ Back", "Previous step");
    ui.play = button("replay-play-button", "▶ Play");
    ui.next = button("replay-next-button", "Step ▶", "Next step");
    [ui.prev, ui.play, ui.next].forEach(function (b) { controls.appendChild(b); });
    var speeds = el("span", "replay-speeds");
    speeds.setAttribute("role", "group"); speeds.setAttribute("aria-label", "Speed");
    ui.speeds = RP.SPEEDS.map(function (s) {
      var b = button("replay-speed-" + s, s + "x", "Speed " + s + " times");
      b.setAttribute("data-speed", s); speeds.appendChild(b);
      return b;
    });
    controls.appendChild(speeds);
    ui.scrub = document.createElement("input");
    ui.scrub.type = "range"; ui.scrub.id = "replay-scrub"; ui.scrub.min = "0"; ui.scrub.max = "0"; ui.scrub.value = "0";
    ui.scrub.setAttribute("aria-label", "Replay step");
    [ui.title, ui.chart, ui.step, ui.plan, ui.reveal, controls, ui.scrub].forEach(function (n) { ui.stage.appendChild(n); });
    panel.appendChild(ui.stage);
    player = RP.player({ baseDelay: 1100, onFrame: showFrame, onState: syncControls });
    wire(toggle);
  }

  function reducedMotion() {
    return document.documentElement.getAttribute("data-reduced-motion") === "true" ||
      (!!window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  }
  function setStatus(text) { if (ui.status) ui.status.textContent = text || ""; }

  function sync() {
    if (!panel || !ui.thisRun) return;
    var cur = recorder.current();
    var usable = !!cur && !blocked && cur.inputs.length > 0;
    ui.thisRun.disabled = !usable; ui.make.disabled = !usable;
    ui.lastRun.disabled = !recorder.saved();
    if (!panel.hidden && blocked) setStatus(blocked);
  }

  function wire(toggle) {
    toggle.addEventListener("click", function () {
      panel.hidden = !panel.hidden;
      toggle.setAttribute("aria-expanded", String(!panel.hidden));
      if (!panel.hidden) { sync(); if (blocked) setStatus(blocked); }
    });
    new MutationObserver(function () { if (panel.hidden && player) player.pause(); }).observe(panel, { attributes: true, attributeFilter: ["hidden"] });
    document.addEventListener("visibilitychange", function () { if (document.hidden && player) player.pause(); });
    ui.thisRun.addEventListener("click", function () { openRecord(recorder.current(), "this run"); });
    ui.lastRun.addEventListener("click", function () { openRecord(recorder.saved(), "your last sailed run"); });
    ui.make.addEventListener("click", makeCode);
    ui.load.addEventListener("click", loadCode);
    ui.code.addEventListener("keydown", function (ev) { if (ev.key === "Enter") loadCode(); });
    ui.play.addEventListener("click", function () { player.toggle(); });
    ui.prev.addEventListener("click", function () { player.step(-1); });
    ui.next.addEventListener("click", function () { player.step(1); });
    ui.speeds.forEach(function (b) { b.addEventListener("click", function () { player.setSpeed(parseInt(b.getAttribute("data-speed"), 10)); }); });
    ui.scrub.addEventListener("input", function () { player.seek(parseInt(ui.scrub.value, 10)); });
    panel.addEventListener("keydown", function (ev) {
      var t = ev.target, tag = t.tagName, isRange = tag === "INPUT" && t.type === "range";
      if (ev.ctrlKey || ev.metaKey || ev.altKey || ui.stage.hidden) return;
      if (ev.key === " " && tag !== "BUTTON" && (tag !== "INPUT" || isRange)) { ev.preventDefault(); player.toggle(); }
      else if ((ev.key === "ArrowRight" || ev.key === "ArrowLeft") && tag !== "INPUT") { ev.preventDefault(); player.step(ev.key === "ArrowRight" ? 1 : -1); }
    });
  }

  function makeCode() {
    var cur = recorder.current();
    if (!cur || blocked) return;
    var code;
    try { code = RP.encode(cur, SCHEMA); } catch (e) { setStatus(e.message); return; }
    ui.code.value = code;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(code).then(function () { setStatus("Replay code copied. Paste it into a bug report or send it to a friend."); },
        function () { setStatus("Copy the replay code from the box."); });
    } else setStatus("Copy the replay code from the box.");
  }
  function loadCode() {
    var d = RP.decode(ui.code.value, SCHEMA);
    if (!d.ok) { setStatus(d.message); return; }
    openRecord(d.record, "that code");
  }

  // ---- playing a record ----------------------------------------------------------------------
  function today() { return window.DeadReckoningDaily ? window.DeadReckoningDaily.today() : ""; }
  function openRecord(record, what) {
    if (!record || !panel) return;
    panel.hidden = false;
    if (!engine) { setStatus("The chart table is still starting. Try again in a moment."); return; }
    var text = JSON.stringify(record), packs = [];
    try { packs = JSON.parse(engine.get("replay_needs")(text)); } catch (e) { packs = []; }
    setStatus("Loading the chart...");
    withPacks(packs, function () { run(record, text, what); }, function () { setStatus("That chart did not load, so the replay cannot run. Try again."); });
  }

  function run(record, text, what) {
    var out;
    try { out = JSON.parse(engine.get("replay_run")(text, today())); } catch (e) { out = null; }
    if (!out || !out.ok) { setStatus((out && out.message) || "The replay could not run."); return; }
    var last = null;
    out.frames.forEach(function (f) { if (f.view) { if (f.view.svg === null) f.view.svg = last; else last = f.view.svg; } });
    loaded = out;
    ui.stage.hidden = false;
    ui.scrub.max = String(out.frames.length - 1);
    var first = out.frames[0].view || {};
    ui.title.textContent = (first.name || "Chart") + " (" + out.steps + " moves, read-only)";
    setStatus("Showing " + what + ". " + (out.rejected ? out.rejected + " move(s) no longer apply and are shown as skipped. " : "") +
      "This replay was recomputed by the game; a code's own claimed result is not trusted.");
    player.setLength(out.frames.length);
    if (reducedMotion()) setStatus(ui.status.textContent + " Reduced motion is on, so it will not play by itself: use Play or Step.");
    else player.play();
  }

  function two(n) { return n >= 10 ? "" + n : "0" + n; }
  function describe(r) {
    var a = r.action;
    var table = { add_leg: "Added a leg", add_wait: "Lay at anchor for an hour", remove_leg: "Removed leg " + ((r.i | 0) + 1), undo: "Undid the last edit",
      clear: "Cleared the plan", sail: "Sailed", clear_point: "Cleared the ruler point", anchor: "Anchored; the passage ends here", allow: r.v ? "Allowing for the charted sea" : "Plotting without the charted sea" };
    if (table[a]) return table[a];
    if (a === "add_named") return "Added a leg: steer " + (r.h < 100 ? "0" : "") + two(r.h) + " at " + r.s / 2 + " kn for " + r.t / 2 + " h";
    if (a === "nudge_heading") return "Leg " + (r.i + 1) + ": heading " + (r.d - OFFSET >= 0 ? "+" : "") + (r.d - OFFSET) + " degrees";
    if (a === "nudge_speed") return "Leg " + (r.i + 1) + ": speed " + (r.d - OFFSET >= 0 ? "+" : "") + (r.d - OFFSET) / 2 + " kn";
    if (a === "nudge_hours") return "Leg " + (r.i + 1) + ": time " + (r.d - OFFSET >= 0 ? "+" : "") + (r.d - OFFSET) / 2 + " h";
    if (a === "helper") return "Added a " + (r.k ? "current-allowing" : "straight") + " leg toward the " + (r.g ? "ruler point" : "flag");
    if (a === "point") return "Marked a ruler point";
    if (a === "set_mode") return r.m ? "Switched to Watch-by-watch" : "Switched to Plan mode";
    if (a === "take_fix") return "Took a fix from landmark reading " + (r.k + 1);
    if (a === "select_ship") return "Planning Ship " + (r.s ? "B" : "A");
    return a;
  }

  function showFrame(i, n) {
    if (!loaded || !loaded.frames[i]) return;
    var f = loaded.frames[i], v = f.view || {};
    ui.chart.innerHTML = v.svg || "";
    ui.step.textContent = i === 0 ? "Start: " + (n - 1) + " moves to watch." : "Step " + i + " of " + (n - 1) + ": " + (f.ok ? describe(f.request) : "Skipped. " + describe(f.request) + (f.message ? " (" + f.message + ")" : ""));
    ui.plan.textContent = "";
    (v.legs || []).forEach(function (l) { ui.plan.appendChild(el("li", "", "Steer " + (l.heading < 100 ? "0" : "") + two(l.heading) + " at " + l.speed + " kn for " + l.hours + " h")); });
    if (v.legs2 && v.legs2.length) v.legs2.forEach(function (l) { ui.plan.appendChild(el("li", "", "Ship B: steer " + (l.heading < 100 ? "0" : "") + two(l.heading) + " at " + l.speed + " kn for " + l.hours + " h")); });
    var r = v.reveal;
    ui.reveal.textContent = r ? r.title + ": " + r.stars_text + ". " + r.lines.join(" ") : "";
    ui.reveal.hidden = !r;
    ui.scrub.value = String(i);
    ui.scrub.setAttribute("aria-valuetext", "Step " + i + " of " + (n - 1));
  }

  function syncControls(s) {
    ui.play.textContent = s.playing ? "⏸ Pause" : (s.index >= s.length - 1 && s.length > 1 ? "↻ Play again" : "▶ Play");
    ui.prev.disabled = s.index <= 0;
    ui.next.disabled = s.index >= s.length - 1;
    ui.speeds.forEach(function (b) { b.setAttribute("aria-pressed", String(parseInt(b.getAttribute("data-speed"), 10) === s.speed)); });
    ui.step.setAttribute("aria-live", s.playing && s.speed >= 4 ? "off" : "polite");
  }

  build();
  // app.js: note() after every engine answer, attach() once the engine exists (the pyodide globals and the lazy-pack loader).
  window.DeadReckoningReplay = {
    note: note, SCHEMA: SCHEMA,
    attach: function (pyodide, packsLoader) { engine = pyodide.globals; withPacks = packsLoader; },
    open: openRecord,
  };
})();
