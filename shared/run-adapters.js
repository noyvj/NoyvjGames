/*
 * What each game feeds into the run records (shared/runs.js). Each adapter only reads the game's own saved state (and,
 * for Aftermath, its run history on this device). First set: the eight climate games except Canopy, whose forest has
 * no turn-by-turn record.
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
})();
