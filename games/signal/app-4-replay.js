/* Signal, part 4 of 5: the recorder and the read-only Replay panel (Z-14).
 *
 * Recorder: after every request the engine ACCEPTED (applyResponse calls A.replayNote) the request is appended to an in-memory
 * run record (shared/replay.js); when a puzzle ends the finished run goes to ONE per-device slot, localStorage "signal:last-run"
 * (never in the save, validated again when read, capped). Resuming a puzzle rebuilds the record from the view (pings in order,
 * then markers), because the order of earlier marks and clears is not stored anywhere.
 *
 * Replay panel: a small container built here (registered in pc-config.json for the Desktop boot). A record (this run, the last
 * finished run, or a pasted REPLAY code) is sent to the engine's replay_run(), which plays it in a SANDBOX (signal_replay.py:
 * a fresh player state, nothing saved, nothing reported), and the returned frames are drawn through renderBoardInto. This part
 * never calls applyResponse, persistState or send(): a replay cannot change the player's save, stats or streak, and cannot submit
 * anything. Speed is a viewer control (a setTimeout chain that is cleared on pause, at the end, on close and when the tab hides);
 * with reduced motion on, a replay never starts by itself. */
(function () {
  "use strict";

  var A = window.SignalPage;
  var $ = A.$, el = A.el, jsonParse = A.jsonParse, renderBoardInto = A.renderBoardInto, startEngine = A.startEngine;

  var RP = window.NoyvjReplay;
  // The schema (action order is part of the replay code format). tests/test_replay_schema.py checks it equals signal_replay.SCHEMA.
  var SCHEMA = {"game": "signal", "actions": ["ping", "mark", "clear_marks", "commit", "give_up"], "args": {"ping": ["r", "c"], "mark": ["r", "c"]}, "max_inputs": 120, "max_arg": 63};
  var LAST_RUN_KEY = "signal:last-run";
  var recorder = RP ? RP.recorder({ schema: SCHEMA, storageKey: LAST_RUN_KEY }) : null;
  var panel = null, ui = {}, loaded = null, player = null, waitTimer = null;

  // ---- recorder ---------------------------------------------------------------------------
  function seedOf(view) { return view.session.type === "practice" ? view.session.code : view.session.date; }

  function resultOf(view) {
    if (!view.result) return null;
    var par = view.result.par;
    return { won: !!view.result.won, score: view.result.pings_used, stats: typeof par === "number" ? [par] : [] };
  }

  // Start a record for the puzzle in view; whatever is already on the board is written as ping inputs then mark inputs.
  function begin(view) {
    var inputs = [];
    view.pings.forEach(function (p) { inputs.push({ action: "ping", r: p.r, c: p.c }); });
    view.marks.forEach(function (m) { inputs.push({ action: "mark", r: m[0], c: m[1] }); });
    var res = resultOf(view);
    if (res) inputs.push({ action: view.marks.length === view.board.k ? "commit" : "give_up" });
    recorder.begin({ seed: seedOf(view), mode: view.session.mode, inputs: inputs, result: res });
  }

  function matches(cur, view) { return !!cur && cur.seed === seedOf(view) && cur.mode === view.session.mode; }

  function note(resp, req) {
    if (!recorder || !req || !resp || !resp.ok || !resp.view) return;
    var view = resp.view, cur = recorder.current(), a = req.action;
    if (a === "reset") begin(view);
    else if (a === "boot" || a === "open" || a === "practice") { if (!matches(cur, view)) begin(view); }
    else if (a === "ping" || a === "mark" || a === "clear_marks" || a === "commit" || a === "give_up") {
      if (!matches(cur, view)) begin(view);
      else recorder.add(req);
      cur = recorder.current();
      var res = resultOf(view);
      if (cur && !cur.result && res) recorder.finish(res);
    }
    syncSources();
  }

  function startRecording() {
    if (recorder && A.view && A.view.session) begin(A.view);
    syncSources();
  }

  // ---- the panel ----------------------------------------------------------------------------
  function button(id, text, label) {
    var b = el("button", "secondary", text);
    b.type = "button";
    b.id = id;
    if (label) b.setAttribute("aria-label", label);
    return b;
  }

  function build() {
    // index.html holds the empty #replay-panel and its toolbar button (the Desktop config needs them by id); everything inside is built here.
    var toggle = $("replay-toggle-button");
    panel = $("replay-panel");
    if (!RP || !toggle || !panel) return;
    panel.appendChild(el("h2", "panel-heading", "Replay"));
    panel.appendChild(el("p", "panel-note", "Watch a run play back move by move. Replays are read-only: they never change your save, stats or streak and send nothing anywhere. A replay code in a bug report lets anyone see the same puzzle and moves."));
    var sources = el("div", "replay-sources");
    ui.thisRun = button("replay-this-button", "Watch this run");
    ui.lastRun = button("replay-last-button", "Watch my last finished run");
    ui.make = button("replay-make-button", "Copy code for this run");
    sources.appendChild(ui.thisRun); sources.appendChild(ui.lastRun); sources.appendChild(ui.make);
    panel.appendChild(sources);
    var paste = el("div", "replay-sources");
    ui.code = document.createElement("input");
    ui.code.type = "text"; ui.code.id = "replay-code"; ui.code.maxLength = 1000; ui.code.autocomplete = "off"; ui.code.spellcheck = false;
    ui.code.placeholder = "REPLAY-SIGNAL-..."; ui.code.setAttribute("aria-label", "Replay code");
    ui.load = button("replay-load-button", "Watch code");
    paste.appendChild(ui.code); paste.appendChild(ui.load);
    panel.appendChild(paste);
    ui.status = el("p", "panel-note");
    ui.status.id = "replay-status";
    ui.status.setAttribute("role", "status");
    panel.appendChild(ui.status);

    ui.stage = el("div", "replay-stage");
    ui.stage.id = "replay-stage";
    ui.stage.tabIndex = 0;
    ui.stage.setAttribute("role", "group");
    ui.stage.setAttribute("aria-label", "Replay player. Space plays or pauses, the left and right arrow keys step.");
    ui.stage.hidden = true;
    ui.title = el("p", "replay-title");
    ui.title.id = "replay-title";
    var wrap = el("div", "replay-board-wrap");   // not "board-wrap": the Desktop shell moves every .board-wrap into its stage
    ui.board = el("div", "board");
    ui.board.id = "replay-board";
    ui.board.setAttribute("aria-label", "Replay board");
    wrap.appendChild(ui.board);
    ui.step = el("p", "replay-step");
    ui.step.id = "replay-step-text";
    ui.step.setAttribute("aria-live", "polite");
    var controls = el("div", "replay-controls");
    ui.prev = button("replay-prev-button", "◀ Back", "Previous step");
    ui.play = button("replay-play-button", "▶ Play");
    ui.next = button("replay-next-button", "Step ▶", "Next step");
    controls.appendChild(ui.prev); controls.appendChild(ui.play); controls.appendChild(ui.next);
    var speeds = el("span", "replay-speeds");
    speeds.setAttribute("role", "group");
    speeds.setAttribute("aria-label", "Speed");
    ui.speeds = RP.SPEEDS.map(function (s) {
      var b = button("replay-speed-" + s, s + "x", "Speed " + s + " times");
      b.setAttribute("data-speed", s);
      speeds.appendChild(b);
      return b;
    });
    controls.appendChild(speeds);
    ui.scrub = document.createElement("input");
    ui.scrub.type = "range"; ui.scrub.id = "replay-scrub"; ui.scrub.min = "0"; ui.scrub.max = "0"; ui.scrub.value = "0";
    ui.scrub.setAttribute("aria-label", "Replay step");
    [ui.title, wrap, ui.step, controls, ui.scrub].forEach(function (n) { ui.stage.appendChild(n); });
    panel.appendChild(ui.stage);

    var result = $("result-panel");
    if (result) {
      ui.watch = button("replay-watch-button", "📼 Watch replay");
      result.insertBefore(ui.watch, $("next-line"));
      ui.watch.addEventListener("click", function () { openRecord(recorder.current(), "your run"); });
    }
    player = RP.player({ baseDelay: 900, onFrame: showFrame, onState: syncControls });
    wirePanel(toggle);
  }

  function reducedMotion() {
    return document.documentElement.getAttribute("data-reduced-motion") === "true" ||
      (!!window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  }

  function setStatus(text) { ui.status.textContent = text || ""; }

  function syncSources() {
    if (!panel) return;
    var cur = recorder.current();
    var usable = !!cur && cur.inputs.length > 0;
    ui.thisRun.disabled = !usable;
    ui.make.disabled = !usable;
    ui.lastRun.disabled = !recorder.saved();
    if (ui.watch) ui.watch.hidden = !(usable && cur.result);
  }

  function wirePanel(toggle) {
    toggle.addEventListener("click", function () { panel.hidden = !panel.hidden; if (!panel.hidden) syncSources(); });
    new MutationObserver(function () { if (panel.hidden && player) player.pause(); }).observe(panel, { attributes: true, attributeFilter: ["hidden"] });
    document.addEventListener("visibilitychange", function () { if (document.hidden && player) player.pause(); });
    ui.thisRun.addEventListener("click", function () { openRecord(recorder.current(), "this run"); });
    ui.lastRun.addEventListener("click", function () { openRecord(recorder.saved(), "your last finished run"); });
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
  function openRecord(record, what) {
    if (!record || !panel) return;
    panel.hidden = false;
    if (waitTimer) { clearInterval(waitTimer); waitTimer = null; }
    if (A.engineReady) { run(record, what); return; }
    setStatus("Waiting for the receiver to warm up...");
    startEngine();
    var tries = 0;
    waitTimer = setInterval(function () {
      tries += 1;
      if (A.engineReady) { clearInterval(waitTimer); waitTimer = null; run(record, what); }
      else if (tries > 300) { clearInterval(waitTimer); waitTimer = null; setStatus("The engine did not start, so the replay cannot run."); }
    }, 200);
  }

  function run(record, what) {
    var out;
    try { out = jsonParse(window.pyodide.globals.get("replay_run")(JSON.stringify(record))); } catch (e) { out = null; }
    if (!out || !out.ok) { setStatus((out && out.message) || "The replay could not run."); return; }
    loaded = out;
    ui.stage.hidden = false;
    ui.scrub.max = String(out.frames.length - 1);
    var first = out.frames[0].view;
    ui.title.textContent = (first && first.session ? first.session.label : "Signal") + " (" + out.steps + " moves, read-only)";
    setStatus("Showing " + what + ". " + (out.rejected ? out.rejected + " move(s) no longer apply and are shown as skipped. " : "") +
      "This replay was recomputed by the game; a code's own claimed result is not trusted.");
    player.setLength(out.frames.length);
    if (reducedMotion()) setStatus(ui.status.textContent + " Reduced motion is on, so it will not play by itself: use Play or Step.");
    else player.play();
  }

  function stepText(i, n, frame) {
    if (i === 0) return "Start: " + (n - 1) + " moves to watch.";
    var text = "Step " + i + " of " + (n - 1) + ": " + (frame.ok ? (frame.message || "") : "Skipped. " + (frame.message || ""));
    var res = frame.view && frame.view.result;
    return i === n - 1 && res ? text + " " + (res.won ? "Signal locked." : "Lost the signal.") : text;
  }

  function showFrame(i, n) {
    if (!loaded || !loaded.frames[i]) return;
    var f = loaded.frames[i];
    var req = f.request;
    renderBoardInto(ui.board, f.view, { readOnly: true, highlight: req && typeof req.r === "number" ? [req.r, req.c] : null });
    ui.step.textContent = stepText(i, n, f);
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

  // what the other parts use (see the File map in CLAUDE.md)
  A.openReplay = openRecord; A.replayInit = startRecording; A.replayNote = note;
})();
