// Boot: load Pyodide, write the shared Python helpers and every grid_*.py module into Pyodide's file system, then run
// game.py (the entry point), which imports them. Add a new Python module to GRID_PY_MODULES below (and to sw.js and
// offline-manifest.json) or the page cannot import it. Keep the list in dependency order; it must match
// _PART_NAMES in game.py (a test checks both against the .py files on disk).
const GRID_PY_MODULES = [
  "grid_rules.py",
  "grid_savecheck.py",
  "grid_runstate.py",
  "grid_state_features.py",
  "grid_challenges.py",
  "grid_town.py",
  "grid_storm.py",
  "grid_rnd.py",
  "grid_market.py",
  "grid_autopilot.py",
  "grid_campaign.py",
  "grid_custom.py",
  "grid_replay.py",
  "grid_newplants.py",
  "grid_neighbours.py",
  "grid_dispatch.py",
  "grid_siting.py",
  "grid_book.py",
  "grid_city.py",
  "grid_island.py",
  "grid_moon.py",
  "grid_brownout.py",
  "grid_family.py",
  "grid_works.py",
  "grid_seasons.py",
  "grid_fault.py",
  "grid_parts.py",
  "grid_continent.py",
  "grid_daily.py",
  "grid_state_round.py",
  "grid_state_extras.py",
  "grid_state.py",
  "grid_sandbox_state.py",
  "grid_whatif.py",
  "grid_career_data.py",
  "grid_career_actions.py",
  "grid_prefs.py",
  "grid_achievements.py",
  "grid_shadow.py",
  "grid_savegame.py",
  "grid_trend.py",
  "grid_panels.py",
  "grid_views.py",
  "grid_messages.py",
  "grid_announce.py",
  "grid_difficulty.py",
  "grid_summary.py",
  "grid_skyline.py",
  "grid_ribbon.py",
  "grid_challenge_ui.py",
  "grid_campaign_ui.py",
  "grid_custom_ui.py",
  "grid_after_action.py",
  "grid_ui.py",
  "grid_deck.py",
  "grid_city_ui.py",
  "grid_calm.py",
  "grid_looks.py",
  "grid_spark.py",
  "grid_note.py",
  "grid_orders.py",
  "grid_restore.py",
  "grid_help.py",
  "grid_crew.py",
  "grid_gift.py",
  "grid_units.py",
  "grid_priority.py",
  "grid_files.py",
  "grid_styles.py",
  "grid_clever.py",
  "grid_bests.py",
  "grid_works_ui.py",
  "grid_seasons_ui.py",
  "grid_fault_ui.py",
  "grid_parts_ui.py",
  "grid_continent_ui.py",
  "grid_features_ui.py",
  "grid_achievement_cards.py",
  "grid_runs.py",
  "grid_sandbox.py",
  "grid_fleet.py",
  "grid_runsetup.py",
  "grid_coach.py",
  "grid_arbitrage.py",
  "grid_schematic.py",
  "grid_realgrid.py",
  "grid_catalogue.py",
  "grid_timeline.py",
  "grid_slots.py",
  "grid_gridley.py",
  "grid_callouts.py",
  "grid_advance.py",
  "grid_careerpanel.py",
  "grid_replay_ui.py",
  "grid_compare.py",
  "grid_newplants_ui.py",
  "grid_neighbours_ui.py",
  "grid_dispatch_ui.py",
  "grid_daily_ui.py",
  "grid_siting_ui.py",
  "grid_weekly.py",
  "grid_viewdata.py",
  "grid_renderer.py",
  "grid_loading.py",
  "grid_handlers_panels.py",
  "grid_handlers_play.py",
  "grid_extras_handlers.py",
  "grid_scenarios_ui.py",
  "grid_brownout_ui.py",
  "grid_family_ui.py",
  "grid_packs.py",
  "grid_watch.py",
];

// Z-6: the weekly challenge card (shared/weekly.js) and its schedule, loaded while Pyodide starts; a page without them just has none.
const weeklyReady = new Promise((resolve) => {
  const tag = document.createElement("script");
  tag.src = "../../shared/weekly.js";
  tag.onload = () => (window.NoyvjWeekly ? window.NoyvjWeekly.load().then(resolve, resolve) : resolve());
  tag.onerror = () => resolve();
  document.head.appendChild(tag);
});

// C-30: the one slow moment is the engine starting. Until then Advance Round says so and cannot be pressed (rounds
// themselves take a few hundredths of a second, so they get no spinner).
function showEngineLoading() {
  const button = document.getElementById("advance-round-button");
  const note = document.createElement("p");
  const label = button.textContent;
  note.id = "grid-loading-note";
  note.className = "comparison-message";
  note.setAttribute("role", "status");
  note.textContent = "Loading the game engine… this can take a few seconds the first time.";
  button.before(note);
  button.disabled = true;
  button.setAttribute("aria-busy", "true");
  button.textContent = "⏳ Loading…";
  return {
    done() {
      note.remove();
      button.disabled = false;
      button.removeAttribute("aria-busy");
      button.textContent = label;
    },
    failed() {
      note.textContent = "The game engine did not load. Check your connection and reload the page.";
    },
  };
}

async function main() {
  const loading = showEngineLoading();
  try {
    await startEngine(loading);
  } catch (error) {
    loading.failed();
    throw error;
  }
}

async function startEngine(loading) {
  const pyodide = await loadPyodide();
  window.pyodide = pyodide; // exposed for the save/load bridge below
  // game.py imports these (see the list at the top of this file); same fetch-then-writeFile pattern as Continuum's ENGINE_MODULES.
  await Promise.all(GRID_PY_MODULES.map(async (name) => {
    const moduleSource = await (await fetch(name)).text();
    pyodide.FS.writeFile(name, moduleSource, { encoding: "utf8" });
  }));
  // LZ-4: grid_packs.py's Python side of the lazy loader (modules.json lists the panels fetched when first opened).
  const lazyPacksSource = await (await fetch("../../shared/lazy_packs.py")).text();
  pyodide.FS.writeFile("lazy_packs.py", lazyPacksSource, { encoding: "utf8" });
  // Shared info-page widget (see shared/info_page.py) -- written into
  // Pyodide's virtual filesystem before game.py runs so `import
  // info_page` resolves normally, same pattern as Continuum's
  // ENGINE_MODULES loop.
  const infoPageSource = await (await fetch("../../shared/info_page.py")).text();
  pyodide.FS.writeFile("info_page.py", infoPageSource, { encoding: "utf8" });
  // Shared comparison-chart component (Z17, see
  // shared/comparison_chart.py) -- same fetch-then-writeFile pattern
  // as info_page.py above, so game.py's `import comparison_chart`
  // resolves normally. Grid's own C15/global-comparison trend-graph
  // code is the reference integration this shared module was
  // generalized from.
  const comparisonChartSource = await (await fetch("../../shared/comparison_chart.py")).text();
  pyodide.FS.writeFile("comparison_chart.py", comparisonChartSource, { encoding: "utf8" });
  // Shared seeded-run helper (shared/seed.py, Z-1) and skill-tree rules (shared/skill_tree.py, W-3):
  // game.py's `import seed` / `import skill_tree` resolve from the virtual filesystem the same way.
  const seedSource = await (await fetch("../../shared/seed.py")).text();
  pyodide.FS.writeFile("seed.py", seedSource, { encoding: "utf8" });
  // Shared ghost-run trace (shared/ghost.py, Z-3c): the best run's clean share and funds are recorded and compared through it.
  const ghostSource = await (await fetch("../../shared/ghost.py")).text();
  pyodide.FS.writeFile("ghost.py", ghostSource, { encoding: "utf8" });
  // Z-6: the shared weekly challenge (shared/weekly.py, and shared/weekly.js loaded below): this game's modifiers are campaign levels.
  const weeklySource = await (await fetch("../../shared/weekly.py")).text();
  pyodide.FS.writeFile("weekly.py", weeklySource, { encoding: "utf8" });
  // FY-25: the site's shared run code (shared/run_code.py) carries a custom scenario to a friend.
  const runCodeSource = await (await fetch("../../shared/run_code.py")).text();
  pyodide.FS.writeFile("run_code.py", runCodeSource, { encoding: "utf8" });
  const skillTreeSource = await (await fetch("../../shared/skill_tree.py")).text();
  pyodide.FS.writeFile("skill_tree.py", skillTreeSource, { encoding: "utf8" });
  const [achievementsJson, changelogJson, code] = await Promise.all([
    fetch("achievements.json").then((response) => response.text()),
    fetch("changelog.json").then((response) => response.text()),
    fetch("game.py").then((response) => response.text()),
  ]);
  window.ACHIEVEMENTS_JSON = achievementsJson;
  window.CHANGELOG_JSON = changelogJson;
  window.REFERENCE_PLANTS_JSON = await fetch('data/reference_plants.json').then((response) => (response.ok ? response.text() : undefined));
  window.COMPONENTS_JSON = await fetch('data/components.json').then((response) => (response.ok ? response.text() : undefined));
  window.SOLAR_CURVE_JSON = await fetch('data/solar_learning_curve.json').then((response) => (response.ok ? response.text() : undefined));
  window.CAPACITY_FACTORS_JSON = await fetch('data/capacity_factors.json').then((response) => (response.ok ? response.text() : undefined));
  await weeklyReady;
  loading.done(); // game.py sets its own button states as it starts
  // A script that ran Python while the files above were still being written leaves Python with a stale folder listing
  // ("No module named 'seed'"); forget it before the game imports its modules.
  pyodide.runPython("import importlib; importlib.invalidate_caches()");
  await pyodide.runPythonAsync(code);
  // R4-GR-13: the real solar price curve, read live from Our World in Data once its panel's pack is loaded (LZ-4, so
  // a visit that never opens it makes no outside request); the dated snapshot stays if the read fails.
  document.addEventListener("noyvj-pack-loaded", (event) => {
    if (!event.detail || event.detail.id !== "solar-curve" || window.SOLAR_CURVE_LIVE_CSV) return;
    fetch("https://ourworldindata.org/grapher/solar-pv-prices-vs-cumulative-capacity.csv")
      .then((response) => (response.ok ? response.text() : Promise.reject()))
      .then((csv) => {
        window.SOLAR_CURVE_LIVE_CSV = csv;
        window.SOLAR_CURVE_LIVE_DATE = new Date().toISOString().slice(0, 10);
        pyodide.globals.get("render")();
      })
      .catch(() => {});
  });

  if (window.GameTutorial) {
    GameTutorial.init(window.GRID_PC_TUTORIAL_STEPS || GRID_TUTORIAL_STEPS, { gameId: "grid" });
  }
  if (window.MobileHud && !window.GridPhoneStrip) { // phones have Grid's own thinner strip (mobile-strip.js)
    // C-20: round and capacity join funds, demand and emissions (the bar scrolls sideways when it is full).
    MobileHud.init([
      { selector: "#round-display", label: "Round" },
      { selector: "#funds-display", label: "Funds" },
      { selector: "#demand-display", label: "Demand" },
      { selector: "#capacity-display", label: "Capacity" },
      { selector: "#emissions-display", label: "Emissions" },
    ]);
  }
  if (window.MobileDock) {
    // TODO.md's "finish the mobile-dock rollout" goal labels this
    // "Grid — plant-build action row", but Grid's six plant rows
    // already keep their own Build/Retire/Maintain buttons inline
    // (unlike Canopy's #plot-grid/#action-panel split, there's no
    // far-apart selection-vs-action gap within a row). The real
    // equivalent friction here is the single action every round of
    // building funnels toward -- Advance Round -- sitting at the very
    // bottom of a long page (status panel + trend graph + six plant
    // rows). Docking it mirrors Canopy/Trade Empire's exact pattern
    // (act on your build without scrolling back to the bottom).
    MobileDock.init("#advance-round-button");
  }
}
main();
