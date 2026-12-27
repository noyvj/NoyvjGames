/*
 * What each game feeds into the run records (shared/runs.js). Each adapter only reads the game's own saved state (and,
 * for Aftermath, Canopy and Continuum, the list of finished runs the game itself keeps on this device). A game with no
 * turn-by-turn record gives numbers only: its series is null and the report card says so.
 */
(function () {
  "use strict";
  const runs = window.NoyvjRuns;
  if (!runs || window.NoyvjRunAdapters) return;
  window.NoyvjRunAdapters = true;

  const num = (v) => (typeof v === "number" && Number.isFinite(v) ? v : null);
  const round1 = (v) => Math.round(v * 10) / 10;
  const series = (values, label, step, better, scale, kind) => {
    const list = Array.isArray(values) ? values.map(num).filter((v) => v !== null).map((v) => round1(v * (scale || 1))) : [];
    return list.length >= 2 ? { label, step, better, kind: kind || "change", values: list } : null;
  };
  const metrics = (rows) => rows.filter((r) => r[1] !== null && r[1] !== undefined && r[1] !== "")
    .map(([label, value, better]) => ({ label, value: typeof value === "number" ? round1(value) : String(value), better: better || null }));
  const words = (key) => String(key).replace(/_/g, " ");

  runs.adapter("herd", (s) => {
    if (!s || !(s.round_number > 1)) return {};
    const actions = {};
    (s.lever_log || []).forEach(([round, key, cost]) => {
      actions[round] = (actions[round] ? actions[round] + ", " : "bought ") + `${words(key)} (${cost})`;
    });
    return { current: { title: "This run", actions,
      metrics: metrics([["Round", s.round_number], ["Funds", num(s.funds), "higher"], ["Herd size", num(s.herd_size)],
        ["Methane now", num(s.methane), "lower"], ["Generation", num(s.generation)]]),
      series: series(s.methane_history, "Methane", "round", "lower") } };
  });

  runs.adapter("thaw", (s) => {
    const r = s && s.region;
    if (!r || !(r.round_number > 1)) return {};
    return { current: { title: "This run",
      metrics: metrics([["Round", r.round_number], ["Temperature", num(r.temperature), "lower"], ["Funds", num(r.funds), "higher"],
        ["Tipping events", num(r.tipping_events), "lower"], ["Longest stable streak", num(r.best_stable_streak), "higher"]]),
      series: series(r.acceleration_history, "Warming acceleration", "round", "lower") } };
  });

  runs.adapter("tide", (s) => {
    if (!s || !(s.season > 1)) return {};
    const actions = {};
    (s.chronicle || []).forEach((entry) => { if (entry && entry.text) actions[entry.season] = entry.text; });
    return { current: { title: "This run", actions,
      metrics: metrics([["Season", s.season], ["Funds", num(s.funds), "higher"], ["Population", num(s.population), "higher"],
        ["Sea level", num(s.sea_level), "lower"], ["Acidity", num(s.acidity), "lower"], ["People displaced", num(s.displaced_total), "lower"]]),
      series: series(s.fish_yield_history, "Fish yield (%)", "season", "higher", 100) } };
  });

  runs.adapter("drift", (s) => {
    if (!s || !(s.round_number > 1)) return {};
    return { current: { title: "This run",
      metrics: metrics([["Round", s.round_number], ["Wellbeing", num(s.wellbeing_score), "higher"],
        ["People settled", num(s.integrated_population), "higher"], ["People arrived", num(s.total_arrivals)], ["Funds", num(s.funds), "higher"]]),
      series: series(s.wellbeing_log, "Wellbeing", "round", "higher") } };
  });

  runs.adapter("grid", (s) => {
    const past = ((s && s.career && s.career.history) || []).map((r, i) => ({
      title: `Finished run ${i + 1}: ${words(r.scenario || "grid")}, grade ${r.grade}`,
      metrics: metrics([["Score", num(r.score), "higher"], ["Rounds", num(r.rounds)], ["Funds left", num(r.funds), "higher"],
        ["Total emissions", num(r.emissions), "lower"], ["Longest disruption-free streak", num(r.streak), "higher"],
        ["Brownouts", num(r.brownouts), "lower"], ["First round at 90% clean", num(r.r90), "lower"]]),
      series: series(r.clean, "Clean share of power (%)", "stage", "higher"),
    }));
    if (!s || !(s.round_number > 1)) return { past };
    const clean = s.clean_fraction_log || [];
    return { past, current: { title: "This run",
      metrics: metrics([["Round", s.round_number], ["Funds", num(s.funds), "higher"], ["Total emissions", num(s.emissions), "lower"],
        ["Longest disruption-free streak", num(s.best_clean_streak), "higher"]]),
      series: series(clean, "Clean share of power (%)", "round", "higher", 100) } };
  }, { finishes: true });

  runs.adapter("loop", (s) => {
    const past = ((s && s.past_chains) || []).map((r, i) => ({
      title: `Finished chain ${i + 1}: ${words(r.category || "goods")}`,
      metrics: metrics([["Score", num(r.score), "higher"], ["Cycles", num(r.cycles)], ["Loop closed on cycle", num(r.closed), "lower"],
        ["Raw material extracted", num(r.extracted), "lower"], ["Trade links", num(r.trade)]]),
      series: series(r.curve, "Share of material reused (%)", "stage", "higher", 100),
    }));
    if (!s || !(s.cycle_number > 1)) return { past };
    return { past, current: { title: "This run",
      metrics: metrics([["Cycle", s.cycle_number], ["Funds", num(s.funds), "higher"], ["Raw material extracted", num(s.total_extracted), "lower"],
        ["Loop closed on cycle", num(s.first_loop_closed_cycle), "lower"]]),
      series: series(s.circular_fraction_log, "Share of material reused (%)", "cycle", "higher", 100) } };
  }, { finishes: true });

  runs.adapter("aftermath", (s) => {
    const describe = (events, title, extra) => {
      const list = (events || []).filter((e) => e && num(e.damage) !== null);
      const actions = {};
      list.forEach((e, i) => { actions[i + 1] = `faced a ${words(e.type)}`; });
      return { title, actions,
        metrics: metrics(extra.concat([["Events faced", list.length], ["Damage taken", list.reduce((t, e) => t + e.damage, 0), "lower"]])),
        series: series([0].concat(list.map((e) => e.damage)), "Damage", "event", "lower", 1, "level") };
    };
    let log = [];
    try { log = JSON.parse(localStorage.getItem("aftermath_run_log_history_v1")) || []; } catch (e) { log = []; }
    const past = (Array.isArray(log) ? log : []).filter(Boolean)
      .map((r) => describe(r.event_log, `Finished run ${r.run_number}`, [["Score", num(r.score), "higher"]]));
    const current = s && (s.event_log || []).length
      ? describe(s.event_log, "This run", [["Resources", num(s.resources), "higher"]]) : null;
    return { past, current };
  }, { finishes: true });

  // ---- games that keep their finished runs ----------------------------------------------------------------------

  const stored = (key) => {
    try {
      const list = JSON.parse(localStorage.getItem(key));
      return Array.isArray(list) ? list.filter(Boolean) : [];
    } catch (e) { return []; }
  };

  // Canopy: "My Forests", the finished sessions the game banks itself.
  runs.adapter("canopy", (s) => {
    const past = stored("canopy_my_forests_v1").map((r) => ({
      title: `Finished forest ${r.id}: ${r.name || words(r.difficulty)}`,
      metrics: metrics([["Standing value", num(r.standing), "higher"], ["Harvested", num(r.income), "higher"],
        ["Biodiversity", num(r.biodiversity), "higher"], ["Community relations", num(r.relations), "higher"],
        ["Seasons survived", num(r.seasons), "higher"], ["Playstyle", r.badge]]),
      series: series(r.series && r.series.standing, "Standing value", "stage", "higher"),
    }));
    const played = s && (s.total_income > 0 || s.total_replants > 0);
    return { past, current: played ? { title: "This run",
      metrics: metrics([["Standing value", num(s.standing_value), "higher"], ["Harvested", num(s.total_income), "higher"],
        ["Community relations", num(s.community_relations), "higher"], ["Plots replanted", num(s.total_replants)]]) } : null };
  }, { finishes: true });

  // Continuum: the settlements filed in the settlement archive.
  runs.adapter("continuum", (s) => {
    const past = stored("continuum-archive-v1").map((r, i) => ({
      title: `Archived settlement ${i + 1}: ${r.name || words(r.era)}`,
      metrics: metrics([["Era reached", words(r.era)], ["Seasons", num(r.seasons)], ["Peak population", num(r.peak_population), "higher"],
        ["Peak sustainability", num(r.peak_score), "higher"], ["Efficiency rank", r.rank], ["Achievements", num(r.achievements), "higher"]]),
    }));
    const city = s && s.current_state && s.current_state.city;
    if (!city || !(city.season > 1)) return { past };
    return { past, current: { title: "This run",
      metrics: metrics([["Era", words(city.era)], ["Season", num(city.season)], ["Population", num(city.population), "higher"]]),
      series: series((city.trajectory || []).map((p) => p && p[3]), "Livability", "recorded season", "higher") } };
  }, { finishes: true });

  // Heist Committee: the game keeps its last few jobs, newest first.
  runs.adapter("heist-committee", (s) => {
    const past = ((s && s.history) || []).slice().reverse().map((job) => ({
      title: `Job: ${words(job.target)}, attempt ${job.attempt} (night ${job.seed})`,
      metrics: metrics([["How it went", words(job.cls)], ["Money made", num(job.net), "higher"], ["Fees paid", num(job.fees), "lower"],
        ["Gear taken", (job.gear || []).length]]),
    }));
    return { past };
  }, { finishes: true });

  // Signal: every finished daily or archive puzzle is in "days" under "date:mode".
  runs.adapter("signal", (s) => {
    const days = (s && s.days) || {};
    const past = Object.keys(days).sort().filter((key) => days[key] && (days[key].result === "won" || days[key].result === "lost"))
      .map((key) => {
        const r = days[key];
        return { title: `${r.kind === "archive" ? "Archive" : "Daily"} puzzle ${key.split(":")[0]}, ${words(r.mode)}`,
          metrics: metrics([["Result", r.result === "won" ? "found them all" : "missed"], ["Pings used", num(r.pings_used), "lower"],
            ["Par", num(r.par)]]) };
      });
    return { past };
  }, { finishes: true });

  // Dead Reckoning: the game keeps the best voyage of each chart, not every attempt.
  runs.adapter("dead-reckoning", (s) => {
    const charts = (s && s.meta && s.meta.charts) || {};
    const past = Object.keys(charts).filter((id) => charts[id] && num(charts[id].best_error_nm) !== null).map((id) => ({
      title: `Best voyage on chart ${id}`,
      metrics: metrics([["Final error (nm)", num(charts[id].best_error_nm), "lower"], ["Stars", num(charts[id].stars), "higher"],
        ["Attempts", num(charts[id].attempts)]]),
    }));
    return { past };
  }, { finishes: true });

  // ---- games where only the run being played can be read --------------------------------------------------------

  const now = (rows, extra) => ({ current: Object.assign({ title: "This run", metrics: metrics(rows) }, extra || {}) });

  runs.adapter("undersleep", (s) => {
    if (!s || !s.runs) return {};
    const mode = s.mode || "days";
    const run = s.runs[mode === "shift" || mode === "jetlag" ? mode : `${mode}:${s.char || "you"}`];
    const days = (run && run.history) || [];
    if (!days.length) return {};
    const last = days[days.length - 1];
    // A leading 0 is the start line: each later value is one day's score, judged on its own.
    return now([["Day", num(last.day)], ["Stars last day", num(last.stars), "higher"], ["Mood", num(last.mood), "higher"],
      ["Energy", num(last.energy), "higher"]],
    { series: days.length >= 2 ? series([0].concat(days.map((d) => d.score)), "Day score", "recent day", "higher", 1, "level") : null });
  });

  runs.adapter("sol", (s) => {
    if (!s || !(s.total_manual_clicks > 0 || s.lifetime_generators_built > 0)) return {};
    return now([["World", s.current_planet], ["Worlds visited", (s.visited_bodies || []).length, "higher"],
      ["Research done", (s.researched_nodes || []).length, "higher"], ["Generators built", num(s.lifetime_generators_built), "higher"],
      ["Sky cities built", num(s.lifetime_sky_cities_built), "higher"], ["Ticks", num(s.total_ticks)]]);
  });

  runs.adapter("trade-empire", (s) => {
    if (!s || !(s.total_sales_count > 0)) return {};
    return now([["Total profit", num(s.total_profit), "higher"], ["Sales", num(s.total_sales_count), "higher"],
      ["Best single sale", num(s.max_profit_ever), "higher"], ["Trade posts", (s.trade_posts || []).length, "higher"],
      ["Research done", (s.unlocked_research || []).length, "higher"]]);
  });

  runs.adapter("pocket-bazaar", (s) => {
    const day = s && s.day;
    if (!day || !(day.served > 0 || day.number > 1)) return {};
    return now([["Market day", num(day.number)], ["Coins", num(s.coins), "higher"], ["Customers served today", num(day.served), "higher"],
      ["Best streak today", num(day.best_streak), "higher"]]);
  });

  runs.adapter("lighthouse", (s) => {
    const r = s && s.run;
    if (!r || !(r.night > 1)) return {};
    const meta = s.meta || {};
    return now([["Night", num(r.night)], ["Reputation", num(r.reputation), "higher"], ["Oil left", num(r.oil), "higher"],
      ["Ships passed (all keeps)", num(meta.ships_passed || 0), "higher"], ["Ships damaged (all keeps)", num(meta.ships_damaged || 0), "lower"]]);
  });

  runs.adapter("last-line", (s) => {
    const r = s && s.run;
    if (!r || !(r.wave > 1)) return {};
    return now([["Wave", num(r.wave), "higher"], ["Lives", num(r.lives), "higher"], ["Gold", num(r.gold), "higher"]]);
  });
})();
