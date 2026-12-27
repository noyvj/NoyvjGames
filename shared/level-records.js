/*
 * R4-XG-18: run records and the map in words for the level-based games. A level game has no turn-by-turn record, so
 * one "run" is one level the save says is solved, with only the numbers the save keeps for it, and the run being
 * played is "Your progress so far". Nothing here is guessed: a level the save does not name is not listed. Read only.
 *
 *   NoyvjLevelRecords.GAMES                 {slug: {noun, many, verb, rows: (state) => [[id, [[label, value, better]]]]}}
 *   NoyvjLevelRecords.records(slug, state)  [{id, name, metrics}] in the order the save lists them
 *   NoyvjLevelRecords.runs(slug, state)     {current, past} for shared/runs.js
 *   NoyvjLevelRecords.describe(slug, state) {title, lines, header, rows} for shared/text-view.js, or null
 */
(function () {
  "use strict";
  if (window.NoyvjLevelRecords) return;

  const num = (v) => (typeof v === "number" && Number.isFinite(v) ? v : null);
  const obj = (v) => (v && typeof v === "object" && !Array.isArray(v) ? v : {});
  const arr = (v) => (Array.isArray(v) ? v : []);
  const words = (key) => String(key).replace(/[_-]+/g, " ");
  const yes = (v) => (v ? "yes" : "no");
  const marks = (flags) => Object.keys(obj(flags)).filter((k) => flags[k] === true).map(words).join(", ") || "none";

  // ---- the shapes a save lists solved levels in -----------------------------------------------------------------
  // {id: value}; ["id", ...]
  const map = (key, metrics) => (s) => Object.keys(obj(s[key])).map((id) => [id, metrics(s[key][id], id, s)]);
  const list = (key, metrics) => (s) => arr(s[key]).filter((id) => typeof id === "string").map((id) => [id, metrics(id, s)]);
  const has = (s, key, id) => (Array.isArray(s[key]) ? s[key].indexOf(id) >= 0 : obj(s[key])[id] !== undefined);
  // How far the hint ladder was opened on this level: 0 when the save has nothing for it.
  const hints = (s, id, key) => ["Hint steps opened", num(obj(s[key || "rungs"])[id]) || 0, "lower"];

  const game = (noun, many, rows, verb) => ({ noun, many, rows, verb: verb || "solved" });

  const GAMES = {
    "ai-mistakes": game("Case", "cases", map("best", (v, id, s) => [["Mark (out of 3)", num(v), "higher"], hints(s, id)])),
    "airlock-sorter": game("Shift", "shifts", map("patches", (v) => [["Star rim", yes(v && v.star)], ["Cleared against the clock", yes(v && v.timed)]]), "patched"),
    "anomaly-catalogue": game("Room", "rooms", map("filed", (v, id, s) => [["Anomalies filed", arr(v).length, "higher"], ["Hint used", yes(has(s, "hinted", id))]]), "surveyed"),
    "assembly-line": game("Floor", "floors", map("medals", (v, id, s) => [["Medals (of 3)", arr(v).length, "higher"], ["Medals held", arr(v).join(", ")], ["Hint used", yes(has(s, "hinted", id))]])),
    "binary-bakery": game("Order", "orders", list("served", (id, s) => [["Fewest flips", num(obj(s.best)[id]), "lower"], ["Right first time", yes(has(s, "first_ring", id))], hints(s, id)]), "served"),
    chronicle: game("Card set", "card sets", (s) => Object.keys(obj(s.sets)).map((id) => {
      const set = obj(s.sets[id]);
      const count = (key) => (Array.isArray(set[key]) ? set[key].length : Object.keys(obj(set[key])).length);
      const solved = [["Timelines", "solved"], ["Who said it", "wsolved"], ["Myth or record", "msolved"], ["Accounts", "asolved"], ["Decisions", "decided"]]
        .map(([label, key]) => [label + " finished", count(key), "higher"]);
      const done = solved.filter((m) => m[1] > 0);
      return [id, done.length ? done : null];
    }).filter((row) => row[1]), "worked on"),
    "circuit-playground": game("Job", "jobs", list("jobs", (id, s) => [["Help asked for", yes(has(s, "helped", id))], hints(s, id, "hints")])),
    constellations: game("Chart", "charts", map("solved", (v, id, s) => [["Lines drawn", num(v), "lower"], hints(s, id, "hints")])),
    "derelict-garden": game("Section", "sections", list("restored", (id, s) => [["Tidy", yes(has(s, "tidy", id))], ["Help used", yes(has(s, "helped", id))]]), "restored"),
    "evidence-hunt": game("Case", "cases", map("best", (v) => [["Seal (out of 3)", num(v), "higher"]]), "closed"),
    "fog-rescue": game("Wood", "woods", map("best", (v, id, s) => [["Fewest lanterns lit", arr(v).length, "lower"], ["At par", yes(has(s, "tags", id))], hints(s, id)])),
    fogwalk: game("Valley", "valleys", map("stars", (v) => [["Stars", marks(v)]]), "charted"),
    "food-bank": game("Week", "weeks", map("records", (v) => [["Records held", Object.keys(obj(v)).map(words).join(", ")]]), "with a record"),
    "glitch-hunter": game("Room", "rooms", map("found", (v, id, s) => [["Glitches found", Object.keys(obj(v)).length, "higher"], ["Left cleanly", yes(has(s, "left", id))], hints(s, id)]), "searched"),
    "housing-board": game("Round", "rounds", map("records", (v, id, s) => [["Plans kept", arr(v).length, "higher"], hints(s, id)]), "with a plan kept"),
    "hull-repair": game("Board", "boards", map("best", (v, id, s) => [hints(s, id)]), "repaired"),
    "keep-talking": game("Job", "jobs", map("solved", (v, id, s) => [["Modules solved", Object.keys(obj(v)).length, "higher"], ["Modules solved with two players", Object.values(obj(v)).filter((bits) => bits & 2).length, "higher"]]), "with modules solved"),
    lexis: game("Rung", "rungs", (s) => Object.keys(obj(s.contact)).filter((id) => s.contact[id] === true).map((id) => [id, [["Contact made", "yes"]]]), "contacted"),
    "loadout-lab": game("Job", "jobs", map("found", (v, id, s) => [["Passing builds found", arr(v).length, "higher"], ["Broken build found", yes(has(s, "broken", id))], hints(s, id)]), "passed"),
    "logic-gates": game("Circuit", "circuits", (s) => {
      const levels = obj(obj(s.meta).levels);
      return Object.keys(levels).filter((id) => levels[id] && levels[id].solved).map((id) => [id,
        [["Fewest chips", num(levels[id].chips), "lower"], ["At par", yes(levels[id].par)], ["Hint steps opened", num(levels[id].hints) || 0, "lower"]]]);
    }),
    "material-match": game("Brief", "briefs", list("cleared", (id, s) => [["Tries", num(obj(s.tries)[id]), "lower"], ["Right first time", yes(has(s, "first", id))], hints(s, id, "hints")]), "cleared"),
    "memory-archivist": game("Memory", "memories", list("restored", (id, s) => [["Restored without a hint", yes(has(s, "nohint", id))], ["Scraps cleaned", yes(has(s, "clean", id))], hints(s, id)]), "restored"),
    "mirror-lab": game("Bench", "benches", map("cleared", (v, id, s) => [["Fewest pieces placed", arr(v).length, "lower"], hints(s, id)]), "cleared"),
    "night-cameras": game("Case", "cases", map("best", (v) => [["Seal", ["Clean", "Steady", "Rough"][v && v.grade] || null], ["Few cameras", yes(v && v.few)]]), "closed"),
    "orbit-maths": game("Sheet", "sheets", list("ticked", (id, s) => [["Right first time", yes(has(s, "first", id))], ["Wrong tries", num(obj(s.tries)[id]) || 0, "lower"], hints(s, id)]), "ticked"),
    "orbital-postmaster": game("Route", "routes", map("delivered", (v) => [["Seals", marks(v)]]), "delivered"),
    overclock: game("Sector", "sectors", (s) => {
      const medals = obj(obj(s.progress).medals);
      return Object.keys(medals).map((id) => [id, [["Medals (of 3)", arr(medals[id]).length, "higher"], ["Medals held", arr(medals[id]).join(", ")]]]);
    }, "cleared"),
    "pattern-match": game("Tape", "tapes", map("best", (v, id, s) => [["Shortest pattern (marks)", String(v).length, "lower"], ["Without help", yes(has(s, "unaided", id))], hints(s, id)])),
    "picture-grid": game("Picture", "pictures", map("solved", (v, id, s) => [["Moves", num(v), "lower"], hints(s, id, "hints")])),
    "query-the-archive": game("Slip", "slips", map("filed", (v, id, s) => [["Tidy query", yes(has(s, "tidy", id))], ["Without help", yes(has(s, "unaided", id))], hints(s, id)]), "filed"),
    "radio-decode": game("Message", "messages", list("filed", (id, s) => [["Wrong entries", num(obj(s.wrong)[id]) || 0, "lower"], hints(s, id)]), "logged"),
    "reaction-bench": game("Order", "orders", map("shelf", (v, id, s) => [["Times balanced", num(v), "higher"], hints(s, id, "hints")]), "shelved"),
    "repair-the-ships-code": game("Repair", "repairs", list("fixed", (id, s) => [["Without help", yes(has(s, "unaided", id))], ["Tidy fix", yes(has(s, "tidy", id))], hints(s, id)]), "made"),
    "robot-repair-shop": game("Robot", "robots", list("fixed", (id, s) => [["Clean repair", yes(has(s, "clean", id))], ["Tag earned", yes(has(s, "tags", id))]]), "fixed"),
    "robot-script": game("Room", "rooms", map("best", (v, id, s) => [["Fewest steps", num(v && v.n), "lower"], hints(s, id)]), "cleared"),
    "rule-finder": game("Case", "cases", map("named", (v, id, s) => [["Tests used", num(v && v.t), "lower"], ["Help used", yes(v && v.a)], hints(s, id)]), "named"),
    "saboteur-puzzle": game("Case", "cases", map("best", (v) => [["Seal", ({ 3: "Clean", 2: "Steady", 1: "Rough" })[v] || null]])),
    "salvage-yard": game("Job", "jobs", map("shelf", (v) => [["Seals", marks(v)]]), "shelved"),
    slingshot: game("Mission", "missions", map("reached", (v, id, s) => [["Fuel used", num(v && v.fuel), "lower"], ["Flights", num(v && v.flights), "lower"], hints(s, id, "hints")]), "reached"),
    "sonar-archive": game("Chart", "charts", map("filed", (v) => [["Seals", marks(v)]]), "filed"),
    "space-museum": game("Room job", "room jobs", list("done", (id, s) => [hints(s, id)]), "done"),
    "station-medic": game("Shift", "shifts", map("best", (v) => [["Seal (out of 3)", num(v), "higher"]]), "seen through"),
    stranded: game("Ending", "endings", list("endings", () => [["Reached", "yes"]]), "reached"),
    "teach-the-machine": game("Lesson", "lessons", map("cleared", (v) => [["Switches on when cleared", arr(v).length]]), "cleared"),
    "terminal-logs": game("Ending", "endings", list("endings", () => [["Reached", "yes"]]), "reached"),
    "the-quiet-program": game("Evening", "evenings", map("won", (v, id, s) => [["Fewest lines", yes(has(s, "short", id))], hints(s, id)]), "delivered"),
    "three-sides-of-the-story": game("Ending", "endings", list("endings", () => [["Reached", "yes"]]), "reached"),
    "water-works": game("Valley", "valleys", map("records", (v, id, s) => [["Plans held", Object.keys(obj(v)).map(words).join(", ")], hints(s, id)]), "with a plan"),
    "zero-g-shift": game("Bay", "bays", map("cleared", (v, id, s) => [["Fewest slides", num(v), "lower"], hints(s, id)]), "cleared"),
  };

  // "c1s3" reads as chapter 1, number 3; "r04" (one lettered series) as 4; a worded id keeps its words.
  function name(noun, id) {
    let found = /^c(\d+)[a-z](\d+)$/.exec(id);
    if (found) return `${noun}, chapter ${found[1]} number ${found[2]}`;
    found = /^[rwvn]0*(\d+)$/.exec(id);
    return found ? `${noun} ${found[1]}` : `${noun} ${words(id)}`;
  }

  function records(slug, state) {
    const entry = GAMES[slug];
    if (!entry || !state || typeof state !== "object") return [];
    try {
      return entry.rows(state).map(([id, metrics]) => ({ id, name: name(entry.noun, id),
        metrics: metrics.filter((m) => m[1] !== null && m[1] !== undefined && m[1] !== "")
          .map(([label, value, better]) => ({ label, value, better: better || null })) }));
    } catch (e) {
      return [];
    }
  }

  const count = (entry, n) => `${entry.many.charAt(0).toUpperCase()}${entry.many.slice(1)} ${entry.verb}: ${n}`;

  function runs(slug, state) {
    const found = records(slug, state);
    if (!found.length) return { current: null, past: [] };
    const entry = GAMES[slug];
    // Totals add only the numbers that mean something added together.
    const totals = [];
    ["Hint steps opened", "Anomalies filed", "Glitches found", "Passing builds found", "Medals (of 3)"].forEach((label) => {
      const values = found.map((r) => r.metrics.filter((m) => m.label === label)[0]).filter(Boolean).map((m) => m.value);
      if (values.length) totals.push({ label: label.replace(" (of 3)", ""), value: values.reduce((a, b) => a + b, 0),
        better: label === "Hint steps opened" ? "lower" : "higher" });
    });
    return {
      current: { title: "Your progress so far",
        metrics: [{ label: `${entry.many.charAt(0).toUpperCase()}${entry.many.slice(1)} ${entry.verb}`, value: found.length, better: "higher" }].concat(totals) },
      // shared/runs.js shows past runs newest first; turned round here so the list reads in the save's own order.
      past: found.map((r) => ({ title: r.name, metrics: r.metrics })).reverse(),
    };
  }

  function describe(slug, state) {
    const found = records(slug, state);
    if (!found.length) return null;
    const entry = GAMES[slug];
    return { title: "Your record in words", lines: [count(entry, found.length) + "."], header: [entry.noun, "What the save keeps"],
      rows: found.map((r) => [r.name, r.metrics.map((m) => `${m.label}: ${m.value}`).join("; ")]) };
  }

  window.NoyvjLevelRecords = { GAMES, records, runs, describe };

  // ---- inside a game -------------------------------------------------------------------------------------------
  const record = window.NoyvjRuns;
  if (record) Object.keys(GAMES).forEach((slug) => record.adapter(slug, (state) => runs(slug, state)));
  const view = window.NoyvjTextView;
  const extras = window.NoyvjExtras;
  if (view && extras && GAMES[extras.slug]) view.add(() => describe(extras.slug, record && record.state()));
})();
