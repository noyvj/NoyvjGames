// Boot: load Pyodide, write the shared Python helpers, challenges.py and every sol_*.py module into Pyodide's file system,
// then run game.py (the entry point), which imports them. Add a new Python module to SOL_PY_MODULES below (and to
// sw.js and offline-manifest.json) or the page cannot import it. Keep the list in dependency order; it must match
// _PART_NAMES in game.py (a test checks both against the .py files on disk).
const SOL_PY_MODULES = [
  "sol_runstate.py",
  "sol_rules.py",
  "sol_ft.py",
  "sol_util.py",
  "sol_story.py",
  "sol_runmods.py",
  "sol_scarcity.py",
  "sol_econ.py",
  "sol_rhythm.py",
  "sol_observatory.py",
  "sol_codex.py",
  "sol_charter.py",
  "sol_doctrines.py",
  "sol_sim.py",
  "sol_headless.py",
  "sol_riddles.py",
  "sol_achievements.py",
  "sol_mastery.py",
  "sol_voices.py",
  "sol_tales.py",
  "sol_panels.py",
  "sol_statsview.py",
  "sol_planner.py",
  "sol_overview.py",
  "sol_actions.py",
  "sol_capsules.py",
  "sol_savestate.py",
  "sol_scarcity_run.py",
  "sol_ghost.py",
  "sol_scarcity_panel.py",
  "sol_charter_panel.py",
  "sol_weekly.py",
  "sol_run.py",
  "sol_session.py",
  "sol_handlers.py",
  "sol_ui.py",
  "sol_why.py",
  "sol_tradeft.py",
  "sol_skins.py",
  "sol_signatures.py",
  "sol_depot.py",
  "sol_album.py",
  "sol_rescue.py",
  "sol_openings.py",
  "sol_relief.py",
  "sol_wonders.py",
  "sol_styles.py",
  "sol_robots.py",
  "sol_coach.py",
  "sol_shelf.py",
  "sol_recipes.py",
  "sol_signals.py",
  "sol_sums.py",
  "sol_windows.py",
  "sol_tidy.py",
  "sol_breakit.py",
  "sol_penpal.py",
  "sol_coop.py",
  "sol_stars.py",
  "sol_watch.py",
];

// Z-6: the weekly challenge card (shared/weekly.js) and its schedule, loaded while Pyodide starts; a page without them just has none.
const weeklyReady = new Promise((resolve) => {
  const tag = document.createElement("script");
  tag.src = "../../shared/weekly.js";
  tag.onload = () => (window.NoyvjWeekly ? window.NoyvjWeekly.load().then(resolve, resolve) : resolve());
  tag.onerror = () => resolve();
  document.head.appendChild(tag);
});

// Every file is asked for at once, while Pyodide itself is still downloading, so a slow connection waits for them together.
function sourcesOf(requests) {
  return Promise.all(requests.map(async ([name, request]) => [name, await (await request).text()]));
}

async function main() {
  // Written into Pyodide's file system before game.py runs, so its imports resolve: the sol_*.py modules listed above, the
  // shared helpers (weekly, export progress, the seeded-run module, the ghost trace) and the Scarcity Run's challenges.py.
  const python = sourcesOf([
    ["weekly.py", fetch("../../shared/weekly.py")],
    ["export_progress.py", fetch("../../shared/export_progress.py")],
    ["seed.py", fetch("../../shared/seed.py")],
    ["challenges.py", fetch("challenges.py")],
    ["ghost.py", fetch("../../shared/ghost.py")],
    ...SOL_PY_MODULES.map((name) => [name, fetch(name)]),
  ]);
  // The achievements and changelog are handed to Python as window globals (ACHIEVEMENTS-SYSTEM-DESIGN.md).
  const data = sourcesOf([
    ["achievements", fetch("achievements.json")],
    ["changelog", fetch("changelog.json")],
    ["game", fetch("game.py")],
  ]);
  const pyodide = await loadPyodide();
  window.pyodide = pyodide; // exposed for the save/load bridge below
  for (const [name, source] of await python) pyodide.FS.writeFile(name, source, { encoding: "utf8" });
  const [[, achievementsJson], [, changelogJson], [, code]] = await data;
  window.ACHIEVEMENTS_JSON = achievementsJson;
  window.CHANGELOG_JSON = changelogJson;
  await weeklyReady;
  await pyodide.runPythonAsync(code);

  if (window.GameTutorial) {
    GameTutorial.init(window.SOL_PC_TUTORIAL_STEPS || SOL_TUTORIAL_STEPS, { gameId: "sol" });
  }
  if (window.MobileHud) {
    MobileHud.init([
      { selector: "#resource-count", label: "Iron" },
      { selector: "#ecology-percent", label: "Ecology" },
    ]);
  }
}
main();
