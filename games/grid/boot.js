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

// The shared Python helpers game.py imports, written beside the game's own modules so `import seed` and the rest resolve.
const GRID_SHARED_PY = [
  "../../shared/lazy_packs.py", // LZ-4: grid_packs.py's side of the lazy loader
  "../../shared/info_page.py",
  "../../shared/comparison_chart.py",
  "../../shared/seed.py", // seeded runs
  "../../shared/ghost.py", // the best run's clean share and funds, recorded and compared
  "../../shared/weekly.py", // the shared weekly challenge
  "../../shared/run_code.py", // carries a custom scenario or a replay to a friend
  "../../shared/skill_tree.py", // the career upgrade tree's rules
];

// The window names game.py reads the JSON files from (an optional one that is missing stays undefined).
const GRID_JSON = {
  ACHIEVEMENTS_JSON: "achievements.json",
  CHANGELOG_JSON: "changelog.json",
  REFERENCE_PLANTS_JSON: "data/reference_plants.json",
  COMPONENTS_JSON: "data/components.json",
  SOLAR_CURVE_JSON: "data/solar_learning_curve.json",
  CAPACITY_FACTORS_JSON: "data/capacity_factors.json",
};

async function startEngine(loading) {
  // Every file is asked for now, while Pyodide is still downloading, instead of one after another once it is ready.
  const text = (url) => fetch(url).then((response) => response.text());
  const files = Promise.all([
    Promise.all(GRID_PY_MODULES.concat(GRID_SHARED_PY).map(async (url) => [url.split("/").pop(), await text(url)])),
    Promise.all(Object.entries(GRID_JSON).map(async ([key, url]) => {
      const response = await fetch(url);
      return [key, response.ok ? await response.text() : undefined];
    })),
    text("game.py"),
  ]);
  files.catch(() => {}); // a failed read is reported by the await below, not as an unhandled rejection meanwhile
  const pyodide = await loadPyodide();
  window.pyodide = pyodide; // exposed for the save/load bridge below
  const [sources, jsonFiles, code] = await files;
  for (const [name, source] of sources) pyodide.FS.writeFile(name, source, { encoding: "utf8" });
  for (const [key, body] of jsonFiles) window[key] = body;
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
