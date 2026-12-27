/*
 * Shared "last played" stamper — planning/TODO.md's Z14 (the shared helper)
 * + Z2 (surfacing it on hub title cards).
 *
 * One script, included unchanged by every game via:
 *   <script src="../../shared/last-played.js" data-game-id="<slug>"></script>
 * (same data-game-id convention as shared/save-widget.js). On every load of
 * a game's own page, it stamps `localStorage["last-played:<slug>"]` with
 * the current time (epoch ms) -- nothing else. The hub's own index.html/
 * script.js reads those keys back (one per game) to render a "Last played
 * ..." badge per title card, distinct from the git-history-sourced "Updated
 * ..." badge (TODO.md L7) already on every card -- that one says when the
 * GAME last changed; this one says when THIS PLAYER, in THIS BROWSER, last
 * opened it.
 *
 * Deliberately client-side/per-browser only, like every other browser-level
 * preference on this site (text-scale, reduced-motion, personal-best
 * stats) -- never touches get_state()/load_state() or the save-code system,
 * since "when did I last open this" isn't part of portable save data and
 * doesn't need to follow a save code to a different browser/device.
 *
 * Deliberately NOT gated on Pyodide finishing (or even existing) -- this
 * fires immediately on script load, so a game that never gets past the
 * Pyodide boot screen still records a "last played" stamp the moment the
 * page was opened, which is the honest definition of "played" for this
 * purpose (visited), not "finished loading."
 */
(function () {
  const SCRIPT = document.currentScript;
  const GAME_ID = SCRIPT && SCRIPT.dataset.gameId;
  if (!GAME_ID) {
    console.error("last-played.js: missing required data-game-id attribute on its <script> tag");
    return;
  }
  try {
    localStorage.setItem("last-played:" + GAME_ID, String(Date.now()));
  } catch (err) {
    // Private-browsing mode, storage quota, or a locked-down browser --
    // failing silently here is correct: this is a "nice to have" freshness
    // badge, not something any game's own functionality depends on.
    console.error("last-played.js: localStorage.setItem failed", err);
  }

  // QI-58: the hub's "Pick up where you stopped" strip also shows the exact thing the player was doing.
  // A game opts in by either calling window.NoyvjResume.set("Day 14, 3 events in") whenever it likes, or by
  // defining a Python function `resume_note()` that returns a short string; the page asks for it when it
  // is hidden or left (never on a timer). A game with neither has its note read off the screen (SCREEN below). The note is one short plain-text line (80 characters at most),
  // kept per browser in localStorage["resume-note:<slug>"] as {t, text}, and never part of a save.
  const NOTE_KEY = "resume-note:" + GAME_ID;
  const NOTE_MAX = 80;
  function clean(text) {
    return String(text === undefined || text === null ? "" : text).replace(/\s+/g, " ").trim().slice(0, NOTE_MAX);
  }
  function setNote(text) {
    const value = clean(text);
    try {
      if (value) localStorage.setItem(NOTE_KEY, JSON.stringify({ t: Date.now(), text: value }));
      else localStorage.removeItem(NOTE_KEY);
    } catch (err) { /* storage blocked: the strip just shows no note */ }
    return value;
  }
  // QI-58, games with no resume_note() of their own: the note is read off the screen, from the headings the
  // game itself uses to name what is open. Each entry is a list of parts, [selector, words before]. The first
  // part must be on screen or nothing is written (an older note is better than a wrong one); later parts are
  // added while the line stays within the limit. A game's own resume_note() or NoyvjResume.set wins.
  const SCREEN = {
    "sol": [["#generator-info"]],
    "grid": [["#round-display"], ["#fossil-share-display"]],
    "aftermath": [["#progress-display"], ["#next-event-display"]],
    "herd": [["#round-display"], ["#herd-display"]],
    "thaw": [["#round-display"], ["#temperature-display"]],
    "loop": [["#cycle-display"], ["#circular-fraction-display"]],
    "drift": [["#round-display"], ["#wellbeing-display"]],
    "trade-empire": [["#ship-1-status", "Ship 1: "]],
    "continuum": [["#era-display"], ["#season-display"], ["#population-display"]],
    "signal": [["#mode-tabs button[aria-pressed='true']", "Puzzle: "]],
    "lexis": [["#station-heading"], ["#scene-status"]],
    "heist-committee": [["#hud-status"], ["#hud-job"]],
    "lighthouse": [["#hud-season"], ["#hud-night", "night "]],
    "pocket-bazaar": [["#stat-day", "Day "], ["#stat-coins", "coins "]],
    "dead-reckoning": [["#chart-title"]],
    "logic-gates": [["#level-title"], ["#level-chapter"]],
    "robot-script": [["#room-heading"]],
    "hull-repair": [["#board-heading"]],
    "station-medic": [["#shift-heading"], ["#shift-chapter"]],
    "stranded": [["#stat-day-value", "Day "], ["#comms-heading"]],
    "evidence-hunt": [["#case-heading"], ["#room-name"]],
    "reaction-bench": [["#bench-heading"], ["#bench-kicker"]],
    "rule-finder": [["#case-heading"], ["#case-drawer"]],
    "constellations": [["#chart-heading"], ["#chart-kicker"]],
    "mirror-lab": [["#bench-heading"]],
    "picture-grid": [["#frame-heading"], ["#frame-kicker"]],
    "teach-the-machine": [["#lesson-heading"], ["#lesson-kicker"]],
    "zero-g-shift": [["#bay-heading"]],
    "slingshot": [["#mission-heading-main"], ["#mission-kicker"]],
    "radio-decode": [["#khz"], ["#bench-heading"]],
    "robot-repair-shop": [["#bench-heading", "Repairing "]],
    "ai-mistakes": [["#case-title"], ["#case-kicker"]],
    "binary-bakery": [["#slip-number"], ["#counter-heading"]],
    "circuit-playground": [["#job-heading"]],
    "last-line": [["#stat-wave", "Next wave "], ["#stat-lives", "lives "]],
    "material-match": [["#brief-heading"]],
    "orbit-maths": [["#sheet-title"]],
    "overclock": [["#mission-heading"], ["#enemy-name"]],
    "pattern-match": [["#tape-title"], ["#tape-kicker"]],
    "query-the-archive": [["#slip-heading"], ["#slip-where"]],
    "repair-the-ships-code": [["#level-title"], ["#level-kicker"]],
    "fog-rescue": [["#wood-title"], ["#wood-kicker"]],
    "water-works": [["#valley-title"], ["#valley-kicker"]],
    "derelict-garden": [["#section-title"], ["#section-kicker"]],
    "memory-archivist": [["#memory-title"], ["#memory-kicker"]],
    "anomaly-catalogue": [["#room-title"], ["#room-kicker"]],
    "food-bank": [["#week-title"], ["#week-kicker"]],
    "housing-board": [["#round-title"], ["#round-kicker"]],
    "glitch-hunter": [["#room-title"]],
    "keep-talking": [["#job-title"]],
    "loadout-lab": [["#job-title"]],
    "saboteur-puzzle": [["#case-title"]],
    "shared-station": [["#room-title"]],
    "terminal-logs": [["#index-summary"]],
    "undersleep": [["#week-status"]],
    "space-museum": [["#room-title"]],
    "the-quiet-program": [["#ev-title"]],
    "night-cameras": [["#case-title"]],
    "three-sides-of-the-story": [["#thread-title"]],
    "airlock-sorter": [["#stat-patches", "patches "]],
    "salvage-yard": [["#stat-shelf", "shelf "]],
    "sonar-archive": [["#stat-charts", "charts "]],
    "orbital-postmaster": [["#stat-delivered", "delivered "]],
    "assembly-line": [["#stat-medals", "medals "]],
    "fogwalk": [["#stat-entries", "landmarks "]],
  };
  // Headings that only name the panel, not anything in it.
  const PLAIN_HEADINGS = ["Decoder bench"];
  // Set by the first tap or key press: a page that was only opened says nothing about where you stopped.
  let touched = false;
  ["pointerdown", "keydown"].forEach((type) => document.addEventListener(type, () => { touched = true; }, true));
  function shownText(selector) {
    const node = document.querySelector(selector);
    if (!node || !node.getClientRects().length || getComputedStyle(node).visibility === "hidden") return "";
    const text = clean(node.textContent);
    return PLAIN_HEADINGS.indexOf(text) >= 0 ? "" : text;
  }
  function readScreen() {
    const parts = SCREEN[GAME_ID];
    if (!parts || !touched || !window.pyodide || document.getElementById("opening-screen")) return;
    let note = "";
    for (let i = 0; i < parts.length; i += 1) {
      const text = shownText(parts[i][0]);
      if (!text) { if (i === 0) return; continue; }
      const next = (note ? note + ", " : "") + (parts[i][1] || "") + text;
      if (note && next.length > NOTE_MAX) continue;
      note = next;
    }
    if (note) setNote(note);
  }
  function pullFromGame() {
    try {
      const py = window.pyodide;
      const fn = py && py.globals && typeof py.globals.get === "function" ? py.globals.get("resume_note") : undefined;
      if (typeof fn !== "function") { readScreen(); return; }
      const result = fn();
      setNote(result);
      if (result && typeof result.destroy === "function") result.destroy();
      if (typeof fn.destroy === "function") fn.destroy();
    } catch (err) { /* a game's note must never break the page */ }
  }
  window.NoyvjResume = { set: setNote, pull: pullFromGame, key: NOTE_KEY };

  // QI-57: the personal stats page (my-stats.html) is built from a small local play log, kept per browser in
  // localStorage["play-log:<slug>"] as {days: {"YYYY-MM-DD": {s: seconds, n: opens}}, hours: [24 numbers of
  // seconds by hour of day]}. Time is counted only while the page is visible, added when it is hidden or left
  // (no timers), and one visible stretch counts at most 30 minutes (a tab left open on a second screen is not
  // play). Only the newest 120 days are kept. Never sent anywhere, never in a save. Turn it off with
  // localStorage["play-log:off"] = "1" (my-stats.html has the switch).
  const LOG_KEY = "play-log:" + GAME_ID;
  const LOG_OFF_KEY = "play-log:off";
  const STRETCH_CAP_S = 1800;
  const KEEP_DAYS = 120;
  let visibleSince = document.visibilityState === "hidden" ? null : Date.now();
  function dayKey(d) {
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  }
  function readLog() {
    try {
      const parsed = JSON.parse(localStorage.getItem(LOG_KEY) || "null");
      if (parsed && typeof parsed === "object" && parsed.days && typeof parsed.days === "object") {
        if (!Array.isArray(parsed.hours) || parsed.hours.length !== 24) parsed.hours = new Array(24).fill(0);
        return parsed;
      }
    } catch (err) { /* start a fresh log */ }
    return { days: {}, hours: new Array(24).fill(0) };
  }
  function writeLog(log) {
    const keys = Object.keys(log.days).sort();
    while (keys.length > KEEP_DAYS) delete log.days[keys.shift()];
    try { localStorage.setItem(LOG_KEY, JSON.stringify(log)); } catch (err) { /* storage blocked */ }
  }
  function logEnabled() {
    try { return localStorage.getItem(LOG_OFF_KEY) !== "1"; } catch (err) { return false; }
  }
  function addOpen() {
    if (!logEnabled()) return;
    const log = readLog();
    const key = dayKey(new Date(Date.now()));
    const day = log.days[key] || (log.days[key] = { s: 0, n: 0 });
    day.n += 1;
    writeLog(log);
  }
  function addVisibleTime() {
    if (visibleSince === null) return;
    const started = visibleSince;
    visibleSince = null;
    if (!logEnabled()) return;
    const seconds = Math.min(STRETCH_CAP_S, Math.max(0, Math.round((Date.now() - started) / 1000)));
    if (seconds < 1) return;
    const log = readLog();
    const when = new Date(started);
    const key = dayKey(when);
    const day = log.days[key] || (log.days[key] = { s: 0, n: 0 });
    day.s += seconds;
    log.hours[when.getHours()] += seconds;
    writeLog(log);
  }
  addOpen();
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "hidden") addVisibleTime();
    else if (visibleSince === null) visibleSince = Date.now();
  });
  window.addEventListener("pagehide", addVisibleTime);
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "hidden") pullFromGame(); });
  window.addEventListener("pagehide", pullFromGame);
})();
