/*
 * R4-PW-27: the people helped counter. For the games where you look after someone, this reads the game's own
 * get_state() after you act and keeps the highest count seen in this device's record (shared/pw-core.js). "Highest
 * seen" means loading an older save never counts the same help twice. Read only: nothing about a game changes.
 *
 * corner.js adds the counts up. NoyvjCare.RULES lists what counts and why; NoyvjCare.count(rule, state) is the sum.
 */
(function () {
  "use strict";
  if (window.NoyvjCare) return;

  // within: the key is inside this object of the state. count: "size" (entries of a list or object), "sum" (entries of every value), "first" (entries of each value's
  // first item) or "number".
  const RULES = {
    "food-bank": { key: "served", count: "sum", label: "household boxes packed" },
    "station-medic": { key: "best", count: "size", label: "shifts of crew looked after" },
    "fog-rescue": { key: "best", count: "size", label: "walks led home through the wood" },
    "robot-repair-shop": { key: "fixed", count: "size", label: "robots put right" },
    "housing-board": { key: "records", count: "first", label: "households given a home" },
    "water-works": { key: "records", count: "size", label: "valleys given a water plan" },
    "sol": { key: "relief_done", count: "size", label: "relief requests answered" },
    "aftermath": { key: "event_index", count: "number", label: "disasters seen through with a town" },
    "stranded": { key: "endings", count: "size", label: "stories with an engineer seen to an ending" },
    "tide": { key: "relocated_total", count: "number", label: "townspeople rehoused before the water came" },
    "drift": { key: "integrated_population", count: "number", label: "new arrivals helped to settle" },
    "lighthouse": { key: "ships_passed", within: "meta", count: "number", label: "ships brought past your light" },
  };

  const sizeOf = (value) => (Array.isArray(value) ? value.length : value && typeof value === "object" ? Object.keys(value).length : 0);

  function count(rule, state) {
    const holder = rule.within ? state && state[rule.within] : state;
    const value = holder && holder[rule.key];
    if (rule.count === "number") return Number.isFinite(value) && value > 0 ? Math.floor(value) : 0;
    if (rule.count === "size") return sizeOf(value);
    const values = value && typeof value === "object" ? Object.values(value) : [];
    return values.reduce((n, item) => n + sizeOf(rule.count === "first" ? (Array.isArray(item) ? item[0] : null) : item), 0);
  }

  window.NoyvjCare = { RULES, count };

  // ---- inside a game -------------------------------------------------------------------------------------------
  const extras = window.NoyvjExtras;
  const pw = window.NoyvjPW;
  const rule = extras && RULES[extras.slug];
  if (!pw || !rule) return;

  function look() {
    const state = window.NoyvjRuns && window.NoyvjRuns.state();
    if (!state) return;
    const n = count(rule, state);
    if (n > 0) pw.record(extras.slug, { care: { [rule.key]: n } });
  }
  let queued = null;
  const soon = () => { if (!queued) queued = setTimeout(() => { queued = null; look(); }, 2500); };
  document.addEventListener("click", soon, true);
  document.addEventListener("keyup", soon, true);
  document.addEventListener("noyvj-level-cue", soon);
  window.addEventListener("pagehide", look);
  window.NoyvjCare.look = look;
})();
