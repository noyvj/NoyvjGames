/*
 * R4-XG-18: what each game's drawn scene or map shows, in words, for the text view (shared/text-view.js). Every line
 * comes from the game's own get_state() or its view (the same numbers its picture is drawn from). Read only.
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

  // Picture boards with no words of their own on the page. These read the engine's own view (what the page draws
  // from), asked with its "open" action, which changes nothing: (view) => [{title, lines?, header?, rows?, replaces}].
  const clue = (blocks) => (blocks.length && blocks.join(" ")) || "0";
  const upTo = (count, make) => Array.from({ length: count }, (_, i) => make(i));
  const column = (i) => "ABCDEFGHIJKLMNOPQRSTUVWXYZ".charAt(i);

  const BOARDS = {
    "picture-grid": (v) => {
      const p = v.picture;
      const wrong = new Set((v.wrong || []).map(([r, c]) => `${r},${c}`));
      const mark = (ch, r, c) => ({ "#": "filled", x: "dot" }[ch] || "blank") + (wrong.has(`${r},${c}`) ? " (wrong)" : "");
      const met = (ok) => (ok ? ", matched" : "");
      return [{
        title: "The frame in words", replaces: "#board-wrap",
        lines: [`${p.gallery}, frame ${p.number}, ${p.width} wide and ${p.height} tall.${p.title ? ` Hung: ${p.title}.` : ""}`,
          "Each clue lists the runs of filled cells in that line, in order. A dot is a cell you marked empty."],
        header: ["Row clue"].concat(p.col_clues.map((c, i) => `Column ${i + 1}: ${clue(c)}${met(v.satisfied.cols[i])}`)),
        rows: v.grid.map((row, r) => [clue(p.row_clues[r]) + met(v.satisfied.rows[r])].concat(row.split("").map((ch, c) => mark(ch, r, c)))),
      }];
    },
    "mirror-lab": (v) => {
      const b = v.bench;
      const placed = new Map(b.placed.map((p) => [`${p.r},${p.c}`, p.words]));
      const sensors = new Map(b.sensors.map((s) => [`${s.r},${s.c}`, s.words]));
      const beams = {};
      (b.beams || []).forEach(([r, c, kind]) => { (beams[`${r},${c}`] = beams[`${r},${c}`] || []).push({ W: "white" }[kind] || kind); });
      const facing = { "^": "north", ">": "east", v: "south", "<": "west" };
      const cell = (ch, r, c) => {
        const at = `${r},${c}`;
        let text = placed.get(at) || sensors.get(at) || { o: "empty slot", "#": "wall", "/": "fixed mirror, slash", "\\": "fixed mirror, backslash" }[ch] ||
          (facing[ch] ? `emitter facing ${facing[ch]}` : "floor");
        if (beams[at]) text += `, crossed by the ${beams[at].join(" and ")} beam`;
        return text;
      };
      return [{
        title: "The bench in words", replaces: "#bench-holder",
        lines: [b.label].concat(b.emitters, b.sensors.map((s) => s.text)),
        header: upTo(b.w, (i) => `Column ${i + 1}`),
        rows: b.rows.map((row, r) => row.split("").map((ch, c) => cell(ch, r, c))),
      }];
    },
    "water-works": (v) => {
      const valley = v.valley;
      const lines = [`${valley.name}, ${valley.year === "dry" ? "dry" : "normal"} year. Spring gives ${valley.year === "dry" ? valley.dry : valley.supply} units. ` +
        `Works cost ${valley.cost} of a budget of ${valley.budget}.`];
      (v.places || []).filter((place) => place.includes(":")).forEach((place) => lines.push(`${place} units.`));
      (v.river || []).forEach((reach) => lines.push(`${reach}.`));
      return [{
        title: "The valley map in words", replaces: "#map-holder", lines,
        header: ["Work", "Cost", "Bought", "Water in it now", "What it does"],
        rows: valley.items.map((item) => [item.label, String(item.cost), item.bought ? "yes" : "no",
          item.kind !== "channel" ? "" : item.bought ? `${item.water} units, share ${item.dial}%` : "none", item.detail]),
      }];
    },
    "circuit-playground": (v) => {
      const parts = v.cards.map((card) => {
        const wires = card.ends.map((end) => `${end.name} (${end.volts}) to ${end.links.map((l) => l.label).join(", ") || "nothing"}`).join("; ");
        const value = (card.values || []).find((x) => x.value === card.value);
        const reading = [value ? value.text : card.value, card.word, card.volts && `${card.volts} across`, card.amps && `${card.amps} through`].filter(Boolean).join(", ");
        return [card.label, `space ${card.slot + 1}`, reading, wires];
      });
      const lines = [`${v.used} of ${v.slots} spaces in use, ${v.wires} wire${v.wires === 1 ? "" : "s"}.`].concat(v.warnings || []);
      if (v.no_ground) lines.push("There is a battery but no ground.");
      const part = { title: "The board in words", replaces: "#board-holder", lines };
      if (parts.length) Object.assign(part, { header: ["Part", "Where", "Reading", "Wires"], rows: parts });
      return [part];
    },
    "fog-rescue": (v) => {
      const wood = v.wood;
      const at = (list, c, r) => list.filter((item) => item.col === c && item.row === r);
      const has = (list, c, r) => (list || []).some((p) => p[0] === c && p[1] === r);
      const cell = (c, r) => {
        const words = [has(wood.open, c, r) ? (has(wood.lit, c, r) ? "lit path" : "path") : "trees"];
        if (wood.cabin.col === c && wood.cabin.row === r) words.push("cabin");
        at(wood.lanterns, c, r).forEach((l) => words.push(`lantern ${l.n + 1}${l.flame ? " (your flame)" : l.reach ? " (in reach)" : ""}`));
        at(wood.creatures, c, r).forEach((x) => words.push(`${x.name}${x.home ? " (home)" : ""}`));
        return words.join(", ");
      };
      return [{
        title: "The wood in words", replaces: "#board",
        lines: [`${wood.name}: ${wood.w} wide and ${wood.h} tall. Paths next to each other join up. Your flame jumps ${wood.reach} steps and ` +
          `is seen from ${wood.glow} steps away.`],
        header: upTo(wood.w, column),
        rows: upTo(wood.h, (r) => upTo(wood.w, (c) => cell(c, r))),
      }];
    },
    "hull-repair": (v) => {
      const b = v.board;
      const where = (cell) => `column ${cell[0] + 1}, row ${cell[1] + 1}`;
      const drawn = b.lines.map((line) => {
        const path = (b.paths || {})[line.c] || [];
        const state = { connected: "joined", drawing: "not finished" }[line.state] || "not started";
        return `${line.name} line, ${state}${path.length > 1 ? `, runs through ${path.map(where).join("; ")}` : ""}.`;
      });
      return [{ title: "The board in words", replaces: "#board-holder",
        lines: [`${b.name}: ${b.w} wide and ${b.h} tall, ${b.empty} of ${b.cells} cells still empty.`].concat(b.words, drawn) }];
    },
    "orbital-postmaster": (v) => {
      const desk = v.desk;
      if (!desk) return [];
      const names = {};
      desk.stations.forEach((s) => { names[s.id] = s.name; });
      const lanesFrom = (id) => desk.lanes.filter((l) => l.a === id || (!l.oneway && l.b === id))
        .map((l) => `${names[l.a === id ? l.b : l.a]} (${l.cost} fuel${l.oneway ? ", one way" : ""})`).join(", ") || "nowhere";
      const parcels = (name, key) => desk.parcels.filter((p) => p[key] === name).map((p) => `${p.letter} ${p.name}`).join(", ") || "none";
      const plan = desk.stops.map((stop) => stop.name);
      return [{
        title: "The station network in words", replaces: "#map",
        lines: [`Plan so far: ${plan.join(", then ")}.`, `Fuel used by the plan: ${desk.lane_fuel} from a tank of ${desk.tank}.`],
        header: ["Station", "Kind", "Flies to", "Parcels waiting here", "Parcels wanted here"],
        rows: desk.stations.map((s) => [s.name, s.kind_name, lanesFrom(s.id), parcels(s.name, "from"), parcels(s.name, "to")]),
      }];
    },
  };

  function describeBoard(slug) {
    if (!BOARDS[slug] || !window.pyodide) return [];
    let handle;
    try {
      handle = window.pyodide.globals.get("handle");
      return handle ? BOARDS[slug](JSON.parse(handle(JSON.stringify({ action: "open" })))) : [];
    } catch (e) {
      return [];                                   // the game is still loading
    } finally {
      if (handle && typeof handle.destroy === "function") handle.destroy();
    }
  }

  window.NoyvjTextAdapters = { RULES, BOARDS, describe, describeBoard };

  const view = window.NoyvjTextView;
  const extras = window.NoyvjExtras;
  if (view && extras && RULES[extras.slug]) view.add(() => describe(extras.slug, window.NoyvjRuns && window.NoyvjRuns.state()));
  if (view && extras && BOARDS[extras.slug]) view.add(() => describeBoard(extras.slug));
})();
