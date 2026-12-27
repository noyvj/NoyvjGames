/*
 * R4-PW-4: finds. A find is a name for an unusual way of playing, noticed from the game's own get_state(): closing a
 * loop without ever trading, say. Finds are kept on this device (pw "finds"), listed in the game's Tools and on your
 * corner, and can be switched off. They score nothing and nothing is required of them.
 *
 *   NoyvjFinds.RULES                 {slug: [{id, name, what, test(state)}]}
 *   NoyvjFinds.check(slug, state)    ids whose test holds for that state
 *   NoyvjFinds.found(slug)           ids kept on this device
 *   NoyvjFinds.keep(slug, ids)       returns the ids that were new
 */
(function () {
  "use strict";
  const pw = window.NoyvjPW;
  if (!pw || window.NoyvjFinds) return;

  const num = (v) => (typeof v === "number" && Number.isFinite(v) ? v : 0);
  const len = (v) => (Array.isArray(v) ? v.length : 0);
  const closed = (s) => num(s.first_loop_closed_cycle) > 0;
  const noTrade = (s) => !num(s.trade_link_investment) && !num(s.regional_trade_investment) && !num(s.overseas_trade_investment);
  const built = (s, type) => num(s.cumulative_built && s.cumulative_built[type]);
  const clean = (s) => s.renewable_50_reached === true;

  // Level games. "Solved" is what the save lists; no hint means the save holds no hint step for that level.
  const keys = (v) => Object.keys(v && typeof v === "object" ? v : {});
  const items = (v) => (Array.isArray(v) ? v : keys(v));
  const without = (solved, used) => items(solved).filter((id) => !(used && used[id])).length;
  const where = (table, test) => keys(table).filter((id) => table[id] && test(table[id])).length;

  const RULES = {
    loop: [
      { id: "local-loop", name: "Local loop", what: "Closed the loop without any trade.", test: (s) => closed(s) && noTrade(s) },
      { id: "one-lever", name: "One lever", what: "Closed the loop putting money into only one kind of circularity.",
        test: (s) => closed(s) && Object.values(s.circularity_investment || {}).filter((n) => num(n) > 0).length === 1 },
      { id: "open-hand", name: "Open hand", what: "Closed the loop and gave surplus away.", test: (s) => closed(s) && num(s.lifetime_pool_donated) > 0 },
    ],
    grid: [
      { id: "sun-and-wind", name: "Sun and wind", what: "Went half clean with no nuclear and no hydro.",
        test: (s) => clean(s) && !built(s, "nuclear") && !built(s, "hydro") },
      { id: "no-batteries", name: "No batteries", what: "Went half clean without building storage.", test: (s) => clean(s) && !built(s, "battery") },
      { id: "no-spanner", name: "Untouched spanner", what: "Went half clean without one maintenance visit.",
        test: (s) => clean(s) && s.maintenance_actions_count === 0 },
    ],
    canopy: [
      { id: "left-to-itself", name: "Left to itself", what: "Earned well without replanting a single plot.",
        test: (s) => num(s.total_income) >= 500 && s.total_replants === 0 },
      { id: "open-door", name: "Open door", what: "Said yes three times or more and never said no.",
        test: (s) => num(s.stakeholder_grants_count) >= 3 && s.stakeholder_declines_count === 0 },
    ],
    tide: [
      { id: "open-shore", name: "Open shore", what: "Fifteen seasons without building any defence.",
        test: (s) => num(s.season) >= 15 && s.capacity && s.capacity.adaptation === 0 },
      { id: "quiet-harbour", name: "Quiet harbour", what: "Fifteen seasons with a very small fleet.",
        test: (s) => num(s.season) >= 15 && s.capacity && num(s.capacity.output) <= 2 },
    ],
    herd: [
      { id: "old-breeds", name: "Old breeds", what: "Certified without any genetics programme.",
        test: (s) => s.certified === true && !num(s.genetics_active) },
      { id: "cattle-only", name: "Just the cows", what: "Certified without ever keeping poultry.",
        test: (s) => s.certified === true && !num(s.poultry_size) },
      { id: "no-pivot", name: "No pivot", what: "Certified without moving into plant foods.",
        test: (s) => s.certified === true && !num(s.plant_pivot_investment) },
    ],
    thaw: [
      { id: "no-tipping", name: "Cold ground", what: "Twenty rounds with no tipping event.",
        test: (s) => s.region && num(s.region.round_number) > 20 && s.region.tipping_events === 0 },
      { id: "no-output", name: "Leave it be", what: "Fifteen rounds without building any output.",
        test: (s) => s.region && num(s.region.round_number) > 15 && s.region.capacity && s.region.capacity.output === 0 },
    ],
    drift: [
      { id: "steady-welcome", name: "Steady welcome", what: "Fifteen rounds of arrivals without ever reaching critical strain.",
        test: (s) => num(s.round_number) > 15 && s.ever_critical_strain === false },
    ],
    aftermath: [
      { id: "walls-first", name: "Walls before wealth", what: "Came through five disasters with nothing built for growth.",
        test: (s) => len(s.event_log) >= 5 && s.growth_capacity === 0 },
      { id: "bare-walls", name: "Bare walls", what: "Came through five disasters with nothing built for resilience and resources to spare.",
        test: (s) => len(s.event_log) >= 5 && s.resilience_capacity === 0 && num(s.resources) > 0 },
    ],
    sol: [
      { id: "no-recyclers", name: "Straight to the source", what: "Built 25 generators without ever building a recycler.",
        test: (s) => num(s.lifetime_generators_built) >= 25 && s.lifetime_recyclers_built === 0 },
      { id: "by-hand", name: "Frontier by hand", what: "Reached a second world without building a single generator.",
        test: (s) => len(s.visited_bodies) >= 2 && s.lifetime_generators_built === 0 },
    ],
    "heist-committee": [
      { id: "empty-pockets", name: "Empty pockets", what: "Pulled off a clean job with no gear at all.",
        test: (s) => (s.history || []).some((j) => j.cls === "clean" && len(j.gear) === 0) },
    ],
    signal: [
      { id: "under-par", name: "Under par", what: "Solved a daily or archive puzzle in fewer pings than par.",
        test: (s) => Object.values(s.days || {}).some((d) => d.result === "won" && num(d.par) > 0 && num(d.pings_used) < d.par) },
    ],
    "last-line": [
      { id: "one-kind", name: "One kind of tower", what: "Reached wave 8 with three or more towers, all the same kind.",
        test: (s) => { const t = Object.values((s.run && s.run.towers) || {}); return num(s.run && s.run.wave) >= 8 && t.length >= 3 && new Set(t.map((x) => x[0])).size === 1; } },
    ],
    "trade-empire": [
      { id: "unschooled", name: "Old hands", what: "Made 25 sales without unlocking any research.",
        test: (s) => num(s.total_sales_count) >= 25 && len(s.unlocked_research) === 0 },
    ],
    "evidence-hunt": [
      { id: "never-wrong", name: "Never wrong", what: "Closed five cases without naming a wrong spirit.",
        test: (s) => Object.keys(s.best || {}).length >= 5 && num(s.tally && s.tally.accusations) >= 5 && !num(s.tally && s.tally.wrong) },
    ],
    "station-medic": [
      { id: "own-cabinet", name: "Own cabinet", what: "Saw eight shifts through without borrowing from the stores.",
        test: (s) => Object.keys(s.best || {}).length >= 8 && s.tally && !num(s.tally.borrows) },
    ],
    lighthouse: [
      { id: "not-a-scratch", name: "Not a scratch", what: "Brought twenty ships past without one being damaged.",
        test: (s) => num(s.meta && s.meta.ships_passed) >= 20 && !num(s.meta && s.meta.ships_damaged) },
    ],
    "ai-mistakes": [
      { id: "own-eyes", name: "Own eyes", what: "Gave five cases their best mark without a suggestion.",
        test: (s) => keys(s.best).filter((id) => s.best[id] === 3 && !(s.rungs && s.rungs[id])).length >= 5 },
    ],
    "airlock-sorter": [
      { id: "calm-watch", name: "Calm watch", what: "Three patches with a star rim, none cleared against the clock.",
        test: (s) => where(s.patches, (p) => p.star) >= 3 && where(s.patches, (p) => p.timed) === 0 },
    ],
    "anomaly-catalogue": [
      { id: "bare-eyes", name: "Bare eyes", what: "Filed ten anomalies without ever using Look closer.",
        test: (s) => Object.values(s.filed || {}).reduce((n, v) => n + len(v), 0) >= 10 && !num(s.lens) },
    ],
    "assembly-line": [
      { id: "all-three", name: "All three at once", what: "Held all three medals on a floor without its hint.",
        test: (s) => keys(s.medals).some((id) => len(s.medals[id]) === 3 && items(s.hinted).indexOf(id) < 0) },
    ],
    "binary-bakery": [
      { id: "first-ring", name: "First ring", what: "Six orders right the first time you rang them up.", test: (s) => len(s.first_ring) >= 6 },
    ],
    "circuit-playground": [
      { id: "own-wiring", name: "Own wiring", what: "Five workbench jobs done without a hint or help.",
        test: (s) => without(s.jobs, s.hints) >= 5 && !len(s.helped) },
    ],
    constellations: [
      { id: "naked-eye", name: "Naked eye", what: "Five charts finished without a hint.", test: (s) => without(s.solved, s.hints) >= 5 },
    ],
    "derelict-garden": [
      { id: "green-thumbs", name: "Green thumbs", what: "Four sections restored without any help.",
        test: (s) => items(s.restored).filter((id) => items(s.helped).indexOf(id) < 0).length >= 4 },
    ],
    "fog-rescue": [
      { id: "straight-home", name: "Straight home", what: "Five woods at par without ever restoring.",
        test: (s) => len(s.tags) >= 5 && !num(s.tally && s.tally.restores) },
    ],
    fogwalk: [
      { id: "light-feet", name: "Light feet", what: "Charted two valleys with both the Light step and Unaided stars.",
        test: (s) => where(s.stars, (v) => v.light && v.unaided) >= 2 },
    ],
    "food-bank": [
      { id: "careful-purse", name: "Careful purse", what: "Held a thrift record in four weeks.", test: (s) => where(s.records, (r) => r.thrift) >= 4 },
    ],
    "glitch-hunter": [
      { id: "leave-it-tidy", name: "Leave it tidy", what: "Left six rooms cleanly.", test: (s) => keys(s.left).length >= 6 },
    ],
    "housing-board": [
      { id: "own-counsel", name: "Own counsel", what: "Kept plans for five rounds without a suggestion.", test: (s) => without(s.records, s.rungs) >= 5 },
    ],
    "hull-repair": [
      { id: "cold-start", name: "Cold start", what: "Eight boards repaired without a hint.", test: (s) => without(s.best, s.rungs) >= 8 },
    ],
    "keep-talking": [
      { id: "two-keys", name: "Two keys", what: "Solved five modules with two players.",
        test: (s) => Object.values(s.solved || {}).reduce((n, mods) => n + Object.values(mods).filter((bits) => bits & 2).length, 0) >= 5 },
    ],
    "loadout-lab": [
      { id: "no-bench-notes", name: "No bench notes", what: "Passed eight jobs without a hint or a clue.",
        test: (s) => without(s.found, s.rungs) >= 8 && !len(s.clues) },
    ],
    lexis: [
      { id: "never-misheard", name: "Never misheard", what: "Made first contact without once being misunderstood.",
        test: (s) => s.contact && s.contact.pulse === true && !(s.flags && s.flags.misunderstood) },
    ],
    "logic-gates": [
      { id: "lean-wiring", name: "Lean wiring", what: "Five circuits wired at par without a hint.",
        test: (s) => where(s.meta && s.meta.levels, (r) => r.solved && r.par && !r.hints) >= 5 },
    ],
    "material-match": [
      { id: "first-pick", name: "First pick", what: "Six briefs cleared on the first try.", test: (s) => len(s.first) >= 6 },
    ],
    "memory-archivist": [
      { id: "no-second-look", name: "No second look", what: "Restored five memories without ever pressing Check.",
        test: (s) => len(s.restored) >= 5 && !len(s.checked) },
    ],
    "mirror-lab": [
      { id: "steady-hands", name: "Steady hands", what: "Eight benches cleared without a hint.", test: (s) => without(s.cleared, s.rungs) >= 8 },
    ],
    "night-cameras": [
      { id: "few-eyes", name: "Few eyes", what: "Closed five cases watching only as many cameras as each one needs.", test: (s) => where(s.best, (b) => b.few) >= 5 },
    ],
    "orbit-maths": [
      { id: "first-reading", name: "First reading", what: "Ten sheets right on the first answer.", test: (s) => len(s.first) >= 10 },
    ],
    "orbital-postmaster": [
      { id: "thrifty-post", name: "Thrifty post", what: "Five routes delivered with both the thrifty and unaided seals.",
        test: (s) => where(s.delivered, (d) => d.thrifty && d.unaided) >= 5 },
    ],
    overclock: [
      { id: "full-marks", name: "Full marks", what: "All three medals in three sectors.",
        test: (s) => Object.values((s.progress && s.progress.medals) || {}).filter((m) => len(m) === 3).length >= 3 },
    ],
    "pattern-match": [
      { id: "plain-ear", name: "Plain ear", what: "Eight tapes solved without help.", test: (s) => len(s.unaided) >= 8 },
    ],
    "picture-grid": [
      { id: "no-nudges", name: "No nudges", what: "Ten pictures hung without a hint.", test: (s) => without(s.solved, s.hints) >= 10 },
    ],
    "query-the-archive": [
      { id: "tidy-clerk", name: "Tidy clerk", what: "Six slips filed with a tidy query.", test: (s) => len(s.tidy) >= 6 },
    ],
    "radio-decode": [
      { id: "steady-ear", name: "Steady ear", what: "Logged eight messages with no hint and no wrong entry.",
        test: (s) => items(s.filed).filter((id) => !(s.rungs && s.rungs[id]) && !(s.wrong && s.wrong[id])).length >= 8 },
    ],
    "reaction-bench": [
      { id: "old-favourite", name: "Old favourite", what: "Balanced the same order three times.",
        test: (s) => Object.values(s.shelf || {}).some((n) => num(n) >= 3) },
    ],
    "repair-the-ships-code": [
      { id: "green-first", name: "Green first time", what: "Eight repairs with every test green on the first Run.", test: (s) => len(s.clean) >= 8 },
    ],
    "robot-repair-shop": [
      { id: "gentle-touch", name: "Gentle touch", what: "Six robots given a clean repair.", test: (s) => len(s.clean) >= 6 },
    ],
    "robot-script": [
      { id: "no-manual", name: "No manual", what: "Ten rooms cleared without a hint.", test: (s) => without(s.best, s.rungs) >= 10 },
    ],
    "rule-finder": [
      { id: "three-tests", name: "Three tests", what: "Named three rules with three tests or fewer and no help.",
        test: (s) => where(s.named, (r) => num(r.t) <= 3 && !r.a) >= 3 },
    ],
    "saboteur-puzzle": [
      { id: "clean-ledger", name: "Clean ledger", what: "Closed five cases with a Clean seal.",
        test: (s) => Object.values(s.best || {}).filter((v) => v === 3).length >= 5 },
    ],
    "salvage-yard": [
      { id: "own-bench", name: "Own bench", what: "Five jobs shelved with both the tidy and unaided seals.",
        test: (s) => where(s.shelf, (v) => v.tidy && v.unaided) >= 5 },
    ],
    slingshot: [
      { id: "one-shot", name: "One shot", what: "Reached five destinations on the first flight.",
        test: (s) => where(s.reached, (r) => r.flights === 1) >= 5 },
    ],
    "sonar-archive": [
      { id: "still-water", name: "Still water", what: "Five charts filed with both the silent and unaided seals.",
        test: (s) => where(s.filed, (v) => v.silent && v.unaided) >= 5 },
    ],
    "space-museum": [
      { id: "own-taste", name: "Own taste", what: "Six room jobs done without a suggestion.",
        test: (s) => items(s.done).filter((id) => !(s.rungs && s.rungs[id])).length >= 6 },
    ],
    stranded: [
      { id: "straight-through", name: "Straight through", what: "Reached an ending without rewinding once.",
        test: (s) => len(s.endings) >= 1 && !num(s.tally && s.tally.rewinds) && !num(s.tally && s.tally.jumps) },
    ],
    "teach-the-machine": [
      { id: "no-nudge", name: "Without a nudge", what: "Cleared five lessons without ever asking for a hint.",
        test: (s) => keys(s.cleared).length >= 5 && !num(s.tally && s.tally.hints) },
    ],
    "terminal-logs": [
      { id: "well-read", name: "Well read", what: "Read a hundred files and reached an ending.", test: (s) => len(s.read) >= 100 && len(s.endings) >= 1 },
    ],
    "the-quiet-program": [
      { id: "short-routes", name: "Short routes", what: "Five evenings delivered with the fewest lines.", test: (s) => len(s.short) >= 5 },
    ],
    "three-sides-of-the-story": [
      { id: "no-going-back", name: "No going back", what: "Reached an ending without rewinding.", test: (s) => len(s.endings) >= 1 && !num(s.rewinds) },
    ],
    "water-works": [
      { id: "own-plan", name: "Own plan", what: "Kept a plan for five valleys without a suggestion.", test: (s) => without(s.records, s.rungs) >= 5 },
    ],
    "zero-g-shift": [
      { id: "clean-lifting", name: "Clean lifting", what: "Five bays cleared without a hint.", test: (s) => without(s.cleared, s.rungs) >= 5 },
    ],
    "pocket-bazaar": [
      { id: "long-queue", name: "Long queue", what: "Served six customers in a row on one market day.",
        test: (s) => num(s.day && s.day.best_streak) >= 6 },
    ],
  };

  function check(slug, state) {
    if (!state || typeof state !== "object" || !RULES[slug]) return [];
    return RULES[slug].filter((rule) => { try { return Boolean(rule.test(state)); } catch (e) { return false; } }).map((r) => r.id);
  }

  const all = () => { const v = pw.get("finds", {}); return v && typeof v === "object" ? v : {}; };
  const found = (slug) => (Array.isArray(all()[slug]) ? all()[slug] : []);
  function keep(slug, ids) {
    const have = found(slug);
    const fresh = ids.filter((id) => have.indexOf(id) < 0);
    if (fresh.length) pw.set("finds", Object.assign(all(), { [slug]: have.concat(fresh) }));
    return fresh;
  }

  window.NoyvjFinds = { RULES, check, found, keep };

  // ---- inside a game -------------------------------------------------------------------------------------------
  const extras = window.NoyvjExtras;
  if (!extras || !RULES[extras.slug]) return;
  const slug = extras.slug;
  const on = () => pw.get("finds-on", true);

  function look() {
    if (!on()) return;
    const state = window.NoyvjRuns && window.NoyvjRuns.state();
    const fresh = keep(slug, check(slug, state));
    if (!fresh.length) return;
    const names = RULES[slug].filter((r) => fresh.indexOf(r.id) >= 0).map((r) => r.name);
    pw.notice("find", { heading: names.length > 1 ? "New finds" : "New find", text: names.join(", ") + ". It is listed under Tools." });
  }
  let queued = null;
  const soon = () => { if (!queued) queued = setTimeout(() => { queued = null; look(); }, 2500); };
  document.addEventListener("click", soon, true);
  document.addEventListener("keyup", soon, true);
  window.NoyvjFinds.look = look;

  function open() {
    const dialog = extras.dialog("Finds");
    const mine = found(slug);
    dialog.body.appendChild(pw.el("p", {}, `Unusual ways of playing that this game notices. ${mine.length} of ${RULES[slug].length} found.`));
    const list = pw.el("ul", { class: "noyvj-finds" });
    RULES[slug].forEach((rule) => {
      const got = mine.indexOf(rule.id) >= 0;
      const item = pw.el("li", { "data-find": rule.id }, got ? `${rule.name}: ${rule.what}` : "Not found yet. ");
      if (!got) {
        const hint = pw.el("button", { type: "button" }, "Show what it takes");
        hint.addEventListener("click", () => { item.textContent = `Not found yet: ${rule.what}`; });
        item.appendChild(hint);
      }
      list.appendChild(item);
    });
    dialog.body.appendChild(list);
  }
  extras.tool({ id: "finds", label: "Finds", order: 46, run: open });
  extras.toggle({ id: "finds-notice", label: "Notice unusual ways of playing", order: 74, key: "pw-finds-on", fallback: true });
})();
