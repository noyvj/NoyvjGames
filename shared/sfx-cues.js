/*
 * The one shared hook that gives games their two cues (planning/TODO.md AU-3): a short "unlock" sound when an
 * achievement is announced and a "level complete" sound when a level is newly solved. No game code is needed.
 *
 *   <script src="../../shared/sfx.js"></script>
 *   <script src="../../shared/sfx-cues.js" data-game-id="mirror-lab"></script>
 *
 * It only reads the page and calls NoyvjSfx.play(), which is silent unless the player has turned sound on
 * (off by default) and has tapped or pressed a key. Nothing is stored and nothing is sent.
 *
 * Where the two signals come from:
 *   - Achievements: the text of a toast (#achievement-toast, #toast) that says "Achievement unlocked: ...".
 *   - Level complete, any of:
 *       a toast (also #notice-toast) saying "Level complete", "challenge complete" and the like;
 *       the game's "N/M" progress counter going up by exactly one (COUNTERS below);
 *       the game's end-of-day card appearing (SHOWN below);
 *       document.dispatchEvent(new CustomEvent("noyvj-level-complete")), which shared/level-select.js does
 *       for a newly completed level and any game may do itself.
 * Signals that arrive together make one pair of sounds: the level first, the achievement after it.
 */
(function () {
  "use strict";
  if (window.NoyvjCues) return;

  var SCRIPT = document.currentScript;
  var GAME_ID = (SCRIPT && SCRIPT.dataset.gameId) || "";

  var ACHIEVEMENT_TOASTS = ["achievement-toast", "toast"];
  var LEVEL_TOASTS = ["achievement-toast", "toast", "notice-toast"];
  // game -> the id of the element that shows solved levels as "N/M"
  var COUNTERS = {
    constellations: "stat-done", "evidence-hunt": "stat-cases", "mirror-lab": "stat-cleared", "picture-grid": "stat-hung",
    "reaction-bench": "stat-shelved", "robot-repair-shop": "stat-fixed", "robot-script": "stat-rooms", "rule-finder": "stat-named",
    slingshot: "stat-done", "station-medic": "stat-shifts", stranded: "stat-endings", "teach-the-machine": "stat-cleared",
    "zero-g-shift": "stat-cleared",
  };
  // game -> the id of a card that is hidden until a day or level ends
  var SHOWN = { "pocket-bazaar": "summary" };

  var COLLECT_MS = 40;             // signals this close together are played as one group
  var ACHIEVEMENT_DELAY = 0.25;    // seconds: lets a game's own cue for the same moment be heard first
  var AFTER_LEVEL_DELAY = 1.0;     // seconds: an achievement earned by finishing a level follows the level sound
  var LEVEL_RECENT_MS = 900;

  var ACHIEVEMENT_TEXT = /\bachievements? (?:unlocked|earned)\s*[:!]|^\W*achievement:/i;
  var LEVEL_TEXT = /\b(?:level|challenge|expedition|trial|contract) complete\b|\bsolved in \d+ ticks?\b/i;
  var COUNT_TEXT = /^\s*(\d+)\s*\/\s*(\d+)\s*$/;

  function isAchievementText(text) { return ACHIEVEMENT_TEXT.test(String(text || "")); }
  function isLevelText(text) { return LEVEL_TEXT.test(String(text || "")); }

  function parseCount(text) {
    var match = COUNT_TEXT.exec(String(text || ""));
    return match ? { have: Number(match[1]), of: Number(match[2]) } : null;
  }

  /** True only for one more solved out of the same total: a loaded save or a reset jumps further or goes down. */
  function countStep(before, after) {
    return Boolean(before && after && before.of === after.of && after.have === before.have + 1);
  }

  // ---------- playing ----------

  var pending = { level: false, achievement: false, timer: null };
  var lastLevelAt = -LEVEL_RECENT_MS;

  function now() { return window.performance && window.performance.now ? window.performance.now() : Date.now(); }

  function play(name, opts) {
    var sfx = window.NoyvjSfx;
    if (sfx) sfx.play(name, opts);
  }

  function flush() {
    var level = pending.level;
    var achievement = pending.achievement;
    pending = { level: false, achievement: false, timer: null };
    if (level) {
      lastLevelAt = now();
      play("level_complete");
      // Said once per finished level, for anything that counts them (shared/difficulty.js).
      document.dispatchEvent(new CustomEvent("noyvj-level-cue", { detail: { game: GAME_ID } }));
    }
    if (achievement) play("unlock", { delay: now() - lastLevelAt < LEVEL_RECENT_MS ? AFTER_LEVEL_DELAY : ACHIEVEMENT_DELAY });
  }

  function signal(kind) {
    pending[kind] = true;
    if (pending.timer === null) pending.timer = window.setTimeout(flush, COLLECT_MS);
  }

  // ---------- watching the page ----------

  function watch(node, onChange, options) {
    new MutationObserver(function () { onChange(node); }).observe(node, options || { childList: true, characterData: true, subtree: true });
  }

  function watchToast(node) {
    var last = node.textContent;
    watch(node, function () {
      var text = node.textContent;
      if (text === last) return;          // a re-render writing the same words is not a new announcement
      last = text;
      if (ACHIEVEMENT_TOASTS.indexOf(node.id) >= 0 && isAchievementText(text)) signal("achievement");
      if (isLevelText(text)) signal("level");
    });
  }

  function watchCounter(node) {
    var last = parseCount(node.textContent);
    watch(node, function () {
      var next = parseCount(node.textContent);
      if (countStep(last, next)) signal("level");
      last = next;
    });
  }

  function watchShown(node) {
    var wasHidden = node.hidden;
    watch(node, function () {
      if (wasHidden && !node.hidden) signal("level");
      wasHidden = node.hidden;
    }, { attributes: true, attributeFilter: ["hidden"] });
  }

  function start() {
    LEVEL_TOASTS.forEach(function (id) {
      var node = document.getElementById(id);
      if (node) watchToast(node);
    });
    var counter = COUNTERS[GAME_ID] && document.getElementById(COUNTERS[GAME_ID]);
    if (counter) watchCounter(counter);
    var card = SHOWN[GAME_ID] && document.getElementById(SHOWN[GAME_ID]);
    if (card) watchShown(card);
  }

  document.addEventListener("noyvj-level-complete", function () { signal("level"); });
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();

  window.NoyvjCues = {
    _testing: {
      COUNTERS: COUNTERS,
      SHOWN: SHOWN,
      isAchievementText: isAchievementText,
      isLevelText: isLevelText,
      parseCount: parseCount,
      countStep: countStep,
    },
  };
})();
