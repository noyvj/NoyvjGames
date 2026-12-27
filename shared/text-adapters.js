/*
 * R4-XG-18: what each game's drawn scene or map shows, in words, for the text view (shared/text-view.js). Every line
 * comes from the game's own get_state() (the same numbers its picture is drawn from). Read only.
 *
 *   NoyvjTextAdapters.RULES        {slug: (state) => [line, ...]}
 *   NoyvjTextAdapters.describe(slug, state)   {title, lines} or null
 */
(function () {
  "use strict";
  if (window.NoyvjTextAdapters) return;

  const num = (v) => (typeof v === "number" && Number.isFinite(v) ? v : 0);
  const n = (v) => String(Math.round(num(v) * 10) / 10);
  const words = (key) => String(key).replace(/_/g, " ");
  const cap = (text) => text.charAt(0).toUpperCase() + text.slice(1);
  const counts = (obj) => Object.keys(obj || {}).filter((k) => num(obj[k]) > 0).map((k) => `${words(k)} ${n(obj[k])}`).join(", ");
  const list = (obj, none) => counts(obj) || none;

  const RULES = {
    grid: (s) => [`Power plants standing: ${list(s.plant_counts, "none")}.`, `Demand this round: ${n(s.demand)}.`,
      `Power held in storage: ${n(s.stored_energy)}.`],
    loop: (s) => {
      const log = s.circular_fraction_log || [];
      return [`Goods being made: ${words(s.goods_category || "goods")}.`,
        `Loop steps invested in: ${list(s.circularity_investment, "none yet")}.`,
        `Trade links: local ${n(s.trade_link_investment)}, regional ${n(s.regional_trade_investment)}, overseas ${n(s.overseas_trade_investment)}.`,
        log.length ? `Share of material reused last cycle: ${n(log[log.length - 1] * 100)}%.` : "No cycle has finished yet."];
    },
    drift: (s) => [`Built in ${s.region_name || "the region"}: ${list(s.capacity, "nothing yet")}.`,
      `People settled: ${n(s.integrated_population)} of ${n(s.total_arrivals)} who have arrived.`],
    thaw: (s) => ["region", "region_b", "region_c", "region_d"].map((key, i) => ({ r: s[key], name: "ABCD".charAt(i) }))
      .filter((x, i) => x.r && (i === 0 || x.r.round_number > 1 || counts(x.r.capacity)))
      .map(({ r, name }) => `Region ${name}: temperature +${n(r.temperature)}, built ${list(r.capacity, "nothing")}, tipping events ${n(r.tipping_events)}.`),
    tide: (s) => [`Built along the shore: ${list(s.capacity, "nothing yet")}.`, `Sea level: ${n(s.sea_level)}.`],
    aftermath: (s) => [`The settlement has ${n(s.growth_capacity)} growth and ${n(s.resilience_capacity)} resilience built.`],
    "trade-empire": (s) => Object.keys(s.ships || {}).map((id) => s.ships[id]).filter((ship) => ship && ship.purchased).map((ship) => {
      const cargo = ship.cargo_good ? `carrying ${n(ship.cargo_qty)} ${words(ship.cargo_good)}` : "empty";
      return ship.destination && !ship.location
        ? `${ship.name}: flying from ${words(ship.origin)} to ${words(ship.destination)}, ${n(ship.transit_ticks_remaining)} ticks to go, ${cargo}.`
        : `${ship.name}: docked at ${words(ship.location)}, ${cargo}.`;
    }),
    continuum: (s) => {
      const city = s.current_state && s.current_state.city;
      if (!city) return [];
      return [`The settlement is in the ${words(city.era)} era with ${n(city.population)} people.`,
        `Buildings: ${list(city.buildings, "none")}.`, `People at work: ${list(city.allocation, "nobody assigned")}.`];
    },
    sol: (s) => Object.keys(s.planet_state || {}).map((name) => ({ name, p: s.planet_state[name] }))
      .filter(({ name, p }) => p && (name === s.current_planet || (s.visited_bodies || []).indexOf(name) >= 0))
      .map(({ name, p }) => `${name}${name === s.current_planet ? " (on screen)" : ""}: ${n(p.resource_count)} resources, ` +
        `${n(p.generator_count)} generators, ${n(p.recycler_count)} recyclers, ecology ${n(p.ecology_health)} of 100.`),
    "last-line": (s) => {
      const run = s.run || {};
      const towers = Object.keys(run.towers || {}).map((pad) => `Plinth ${pad}: ${words(run.towers[pad][0])} tower, level ${n(run.towers[pad][1])}.`);
      return [`Wave ${n(run.wave || 1)}.`].concat(towers.length ? towers : ["No towers placed yet."]);
    },
    lighthouse: (s) => {
      const run = s.run;
      if (!run) return [];
      return [`Night ${n(run.night)}, ${words(run.phase || "evening")}. Oil left: ${n(run.oil)}.`,
        `Condition out of 100: ${list(run.structure, "not recorded")}.`];
    },
  };

  function describe(slug, state) {
    if (!RULES[slug] || !state || typeof state !== "object") return null;
    try {
      const lines = RULES[slug](state).filter(Boolean).map(cap);
      return lines.length ? { title: "The scene in words", lines } : null;
    } catch (e) {
      return null;
    }
  }

  window.NoyvjTextAdapters = { RULES, describe };

  const view = window.NoyvjTextView;
  const extras = window.NoyvjExtras;
  if (view && extras && RULES[extras.slug]) view.add(() => describe(extras.slug, window.NoyvjRuns && window.NoyvjRuns.state()));
})();
