/* Station Medic: the run recorder and the read-only Replay panel (FY-D4, the shared replay format shared/replay.js).
 *
 * Recorder: after every draw ("station-medic-rendered") the shift on screen is written as a record from the engine's
 * run_record(): seed = shift id, inputs = the actions taken (so Undo and Restore are reflected). A finished shift also goes to
 * one per-device slot, localStorage "station-medic:last-run" (never in the save). shared/report-problem.js can attach its code.
 *
 * Replay panel: built here (index.html holds the empty #replay-panel and its button). A record (this shift, the last finished
 * one or a pasted REPLAY code) goes to the engine's replay_run(), which plays it on a fresh copy of the shift (sm_replay.py):
 * nothing is saved or sent. The replay engine and the shift's chapter load the first time they are needed (modules.json).
 * Playing is a viewer control; with reduced motion on it never starts by itself. */
(function () {
  "use strict";
  var RP = window.NoyvjReplay;
  var $ = function (id) { return document.getElementById(id); };
  // The ORDER of actions is part of the code format. tests/test_replay.py checks it equals sm_replay.SCHEMA.
  var SCHEMA = {"game": "station-medic", "actions": ["scan", "treat", "band", "robot", "isolate", "release", "comfort", "borrow"], "args": {"scan": ["p", "t"], "treat": ["p", "x"], "band": ["p"], "robot": ["p"], "isolate": ["p"], "release": ["p"], "comfort": ["p"], "borrow": ["item"]}, "max_inputs": 200, "max_arg": 99};
  var recorder = RP ? RP.recorder({ schema: SCHEMA, storageKey: "station-medic:last-run" }) : null;
  var engine = null, panel = null, player = null, loaded = null, ui = {};

  // ---- recorder -----------------------------------------------------------------------------
  function toInput(token) {
    var parts = token.split(":"), one = { action: parts[0] };
    (SCHEMA.args[parts[0]] || []).forEach(function (name, i) { one[name] = Number(parts[i + 1]); });
    return one;
  }
  function record() {
    if (!recorder || !engine) return;
    var run;
    try { run = JSON.parse(engine.get("run_record")()); } catch (e) { return; }
    recorder.begin({ seed: run.shift, mode: run.mode, inputs: run.tokens.map(toInput), result: null });
    if (run.done) recorder.finish({ won: true, score: run.grade, stats: [run.cost] });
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
    var b = el("button", "", text);
    b.type = "button"; b.id = id;
    b.setAttribute("data-testid", "station-medic-" + id);
    if (label) b.setAttribute("aria-label", label);
    return b;
  }
  function row(nodes) {
    var div = el("div", "replay-row");
    nodes.forEach(function (n) { div.appendChild(n); });
    return div;
  }

  function build() {
    var toggle = $("replay-toggle-button");
    panel = $("replay-panel");
    if (!RP || !toggle || !panel) return;
    var heading = el("h2", "", "Replay");
    heading.id = "replay-heading";
    panel.appendChild(heading);
    panel.appendChild(el("p", "note", "Watch a shift play back action by action. Replays are read-only: they never change your seals, Record or tally and send nothing anywhere. A replay code in a bug report lets anyone see the same shift and actions."));
    ui.thisRun = button("replay-this-button", "Watch this shift");
    ui.lastRun = button("replay-last-button", "Watch my last finished shift");
    ui.make = button("replay-make-button", "Copy code for this shift");
    panel.appendChild(row([ui.thisRun, ui.lastRun, ui.make]));
    ui.code = document.createElement("input");
    ui.code.type = "text"; ui.code.id = "replay-code"; ui.code.maxLength = 1000; ui.code.autocomplete = "off"; ui.code.spellcheck = false;
    ui.code.placeholder = "REPLAY-STATIONMEDIC-..."; ui.code.setAttribute("aria-label", "Replay code");
    ui.load = button("replay-load-button", "Watch code");
    panel.appendChild(row([ui.code, ui.load]));
    ui.status = el("p", "note");
    ui.status.id = "replay-status"; ui.status.setAttribute("role", "status");
    panel.appendChild(ui.status);

    ui.stage = el("div", "replay-stage");
    ui.stage.id = "replay-stage"; ui.stage.tabIndex = 0; ui.stage.hidden = true;
    ui.stage.setAttribute("role", "group");
    ui.stage.setAttribute("aria-label", "Replay player. Space plays or pauses, the left and right arrow keys step.");
    ui.title = el("p", "replay-title"); ui.title.id = "replay-title";
    ui.step = el("p", "replay-step"); ui.step.id = "replay-step-text"; ui.step.setAttribute("aria-live", "polite");
    ui.patients = el("ul", "replay-patients"); ui.patients.id = "replay-patients";
    ui.shelves = el("p", "note"); ui.shelves.id = "replay-shelves";
    ui.prev = button("replay-prev-button", "◀ Back", "Previous step");
    ui.play = button("replay-play-button", "▶ Play");
    ui.next = button("replay-next-button", "Step ▶", "Next step");
    var speeds = el("span", "replay-speeds");
    speeds.setAttribute("role", "group"); speeds.setAttribute("aria-label", "Speed");
    ui.speeds = RP.SPEEDS.map(function (s) {
      var b = button("replay-speed-" + s, s + "x", "Speed " + s + " times");
      b.setAttribute("data-speed", s); speeds.appendChild(b);
      return b;
    });
    ui.scrub = document.createElement("input");
    ui.scrub.type = "range"; ui.scrub.id = "replay-scrub"; ui.scrub.min = "0"; ui.scrub.max = "0"; ui.scrub.value = "0";
    ui.scrub.setAttribute("aria-label", "Replay step");
    [ui.title, ui.step, ui.patients, ui.shelves, row([ui.prev, ui.play, ui.next, speeds]), ui.scrub].forEach(function (n) { ui.stage.appendChild(n); });
    panel.appendChild(ui.stage);
    player = RP.player({ baseDelay: 1100, onFrame: showFrame, onState: syncControls });
    wire(toggle);
    sync();
  }

  function reducedMotion() {
    return document.documentElement.getAttribute("data-reduced-motion") === "true" ||
      (!!window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  }
  function setStatus(text) { if (ui.status) ui.status.textContent = text || ""; }
  function sync() {
    if (!ui.thisRun) return;
    var cur = recorder.current(), usable = !!cur && cur.inputs.length > 0;
    ui.thisRun.disabled = !usable; ui.make.disabled = !usable;
    ui.lastRun.disabled = !recorder.saved();
  }

  function wire(toggle) {
    toggle.addEventListener("click", function () {
      panel.hidden = !panel.hidden;
      toggle.setAttribute("aria-expanded", String(!panel.hidden));
      if (!panel.hidden) sync();
    });
    new MutationObserver(function () { if (panel.hidden) player.pause(); }).observe(panel, { attributes: true, attributeFilter: ["hidden"] });
    document.addEventListener("visibilitychange", function () { if (document.hidden) player.pause(); });
    ui.thisRun.addEventListener("click", function () { openRecord(recorder.current(), "this shift"); });
    ui.lastRun.addEventListener("click", function () { openRecord(recorder.saved(), "your last finished shift"); });
    ui.make.addEventListener("click", makeCode);
    ui.load.addEventListener("click", loadCode);
    ui.code.addEventListener("keydown", function (ev) { if (ev.key === "Enter") loadCode(); });
    ui.play.addEventListener("click", function () { player.toggle(); });
    ui.prev.addEventListener("click", function () { player.step(-1); });
    ui.next.addEventListener("click", function () { player.step(1); });
    ui.speeds.forEach(function (b) { b.addEventListener("click", function () { player.setSpeed(parseInt(b.getAttribute("data-speed"), 10)); }); });
    ui.scrub.addEventListener("input", function () { player.seek(parseInt(ui.scrub.value, 10)); });
    // keys pressed inside the panel stay here, so S, T, Z and 1 to 4 do not act on the shift behind it
    panel.addEventListener("keydown", function (ev) {
      var t = ev.target, tag = t.tagName, isRange = tag === "INPUT" && t.type === "range";
      if (ev.ctrlKey || ev.metaKey || ev.altKey || ev.key === "Escape") return;
      ev.stopPropagation();
      if (ui.stage.hidden) return;
      if (ev.key === " " && tag !== "BUTTON" && (tag !== "INPUT" || isRange)) { ev.preventDefault(); player.toggle(); }
      else if ((ev.key === "ArrowRight" || ev.key === "ArrowLeft") && tag !== "INPUT") { ev.preventDefault(); player.step(ev.key === "ArrowRight" ? 1 : -1); }
    });
  }

  function makeCode() {
    var cur = recorder.current();
    if (!cur) return;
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
  function openRecord(rec, what) {
    if (!rec || !panel) return;
    panel.hidden = false;
    if (!engine || !window.NoyvjPacks) { setStatus("The infirmary is still starting. Try again in a moment."); return; }
    var packs = JSON.parse(engine.get("needs")(JSON.stringify({ action: "pick", shift: rec.seed })));
    setStatus("Loading the replay...");
    window.NoyvjPacks.requires(packs.concat(["replay"])).then(function () { run(rec, what); },
      function () { setStatus("That did not load, so the replay cannot run. Try again."); });
  }

  function run(rec, what) {
    var out;
    try { out = JSON.parse(engine.get("replay_run")(JSON.stringify(rec))); } catch (e) { out = null; }
    if (!out || !out.ok) { setStatus((out && out.message) || "The replay could not run."); return; }
    loaded = out;
    ui.stage.hidden = false;
    ui.scrub.max = String(out.frames.length - 1);
    ui.title.textContent = "Shift " + out.record.seed + ": " + out.frames[0].view.title + " (" + out.steps + " actions, read-only)";
    setStatus("Showing " + what + ". " + (out.rejected ? out.rejected + " action(s) no longer apply and are shown as skipped. " : "") +
      "This replay was recomputed by the game; a code's own claimed result is not trusted.");
    player.setLength(out.frames.length);
    if (reducedMotion()) setStatus(ui.status.textContent + " Reduced motion is on, so it will not play by itself: use Play or Step.");
    else player.play();
  }

  function showFrame(i, n) {
    if (!loaded || !loaded.frames[i]) return;
    var f = loaded.frames[i], v = f.view;
    ui.step.textContent = (i === 0 ? "Start: " + (n - 1) + " actions to watch." : "Step " + i + " of " + (n - 1) + ": " + (f.ok ? f.message : "Skipped. " + f.message)) +
      (v.done ? " Shift done: " + v.seal + " seal, cost " + v.cost + "." : "");
    ui.patients.textContent = "";
    v.patients.forEach(function (p) {
      var bits = [p.settled ? "settled" : "waiting"];
      if (p.room) bits.push("in the cold room");
      if (p.cost) bits.push("cost " + p.cost);
      ui.patients.appendChild(el("li", "", p.name + ": " + bits.join(", ") + (p.readings.length ? ". " + p.readings.join("; ") : "")));
    });
    ui.shelves.textContent = "Shelves: " + v.shelves.map(function (s) { return s.name + " " + s.count; }).join(", ");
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
  document.addEventListener("station-medic-rendered", record);
  // app.js calls attach() once the engine exists
  window.StationMedicReplay = { SCHEMA: SCHEMA, attach: function (pyodide) { engine = pyodide.globals; } };
})();
