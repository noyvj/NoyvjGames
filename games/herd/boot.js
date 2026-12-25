// Boot: load Pyodide, write the shared Python helpers and every herd_*.py module into Pyodide's file system, then run
// game.py (the entry point), which imports them. Add a new Python module to HERD_PY_MODULES below (and to sw.js and
// offline-manifest.json) or the page cannot import it.
const HERD_PY_MODULES = [
  "herd_rules.py",
  "herd_nature.py",
  "herd_runstate.py",
  "herd_util.py",
  "herd_modifiers.py",
  "herd_paddocks.py",
  "herd_mix.py",
  "herd_model.py",
  "herd_buyundo.py",
  "herd_purchases.py",
  "herd_blind.py",
  "herd_visuals.py",
  "herd_messages.py",
  "herd_achievements.py",
  "herd_pasture.py",
  "herd_changelog.py",
  "herd_sandbox.py",
  "herd_barns.py",
  "herd_loadouts.py",
  "herd_rules_ui.py",
  "herd_ledger.py",
  "herd_succession.py",
  "herd_crate.py",
  "herd_ladder.py",
  "herd_rivals.py",
  "herd_snapshot.py",
  "herd_modes_state.py",
  "herd_extras.py",
  "herd_collection.py",
  "herd_round.py",
  "herd_explain.py",
  "herd_planner.py",
  "herd_pins.py",
  "herd_mixer.py",
  "herd_family.py",
  "herd_profile.py",
  "herd_savegame.py",
  "herd_settings_code.py",
  "herd_summary.py",
  "herd_modes.py",
  "herd_week.py",
  "herd_weekly.py",
  "herd_renderer.py",
  "herd_loading.py",
  "herd_handlers_play.py",
  "herd_handlers_panels.py",
  "herd_handlers_modes.py",
  "herd_watch.py",
  "herd_desk.py",
  "herd_more.py",
];

// FY-D6: the weekly challenge card (shared/weekly.js) and its schedule, loaded while Pyodide starts; a page without them just has none.
const weeklyReady = new Promise((resolve) => {
  const tag = document.createElement("script");
  tag.src = "../../shared/weekly.js";
  tag.onload = () => (window.NoyvjWeekly ? window.NoyvjWeekly.load().then(resolve, resolve) : resolve());
  tag.onerror = () => resolve();
  document.head.appendChild(tag);
});

async function main() {
  const pyodide = await loadPyodide();
  window.pyodide = pyodide; // exposed for the save/load bridge below
  // game.py imports these (see the list at the top of this file); same fetch-then-writeFile pattern as Continuum's ENGINE_MODULES.
  await Promise.all(HERD_PY_MODULES.map(async (name) => {
    const moduleSource = await (await fetch(name)).text();
    pyodide.FS.writeFile(name, moduleSource, { encoding: "utf8" });
  }));
  // Shared info-page widget (see shared/info_page.py) -- written into
  // Pyodide's virtual filesystem before game.py runs so `import
  // info_page` resolves normally, same pattern as Continuum's
  // ENGINE_MODULES loop.
  const infoPageSource = await (await fetch("../../shared/info_page.py")).text();
  pyodide.FS.writeFile("info_page.py", infoPageSource, { encoding: "utf8" });
  // Shared comparison-chart component (Z17, see
  // shared/comparison_chart.py) -- same fetch-then-writeFile pattern
  // as info_page.py above, so game.py's `import comparison_chart`
  // resolves normally. Powers the F15 real-world comparison chart.
  const comparisonChartSource = await (await fetch("../../shared/comparison_chart.py")).text();
  pyodide.FS.writeFile("comparison_chart.py", comparisonChartSource, { encoding: "utf8" });
  // Z-3e: the shared best-farm ghost (shared/ghost.py): rounds are recorded and compared through it.
  const ghostSource = await (await fetch("../../shared/ghost.py")).text();
  pyodide.FS.writeFile("ghost.py", ghostSource, { encoding: "utf8" });
  // F-25: the shared progress-code helper (shared/export_progress.py) for the settings code.
  const exportProgressSource = await (await fetch("../../shared/export_progress.py")).text();
  pyodide.FS.writeFile("export_progress.py", exportProgressSource, { encoding: "utf8" });
  // ACHIEVEMENTS-SYSTEM-DESIGN.md §2/§7: fetch achievements.json
  // alongside game.py and hand it to Python as a window global before
  // game.py runs, same convention as SOL/Grid/Canopy.
  // "What's New" changelog (K16, planning/TODO.md) -- same fetch
  // convention as achievements.json above.
  const [achievementsJson, changelogJson, code] = await Promise.all([
    fetch("achievements.json").then((response) => response.text()),
    fetch("changelog.json").then((response) => response.text()),
    fetch("game.py").then((response) => response.text()),
  ]);
  window.ACHIEVEMENTS_JSON = achievementsJson;
  window.CHANGELOG_JSON = changelogJson;
  // FY-D6: the shared weekly challenge (shared/weekly.py, and shared/weekly.js loaded above).
  pyodide.FS.writeFile("weekly.py", await (await fetch("../../shared/weekly.py")).text(), { encoding: "utf8" });
  await weeklyReady;
  pyodide.runPython("import importlib; importlib.invalidate_caches()"); // files written just now must all be importable
  await pyodide.runPythonAsync(code);

  // R4-PH: the More to do panel (field notebook and the rest), added after the game so the page is ready.
  ["more-panel.js", "more.js"].forEach((src) => {
    const script = document.createElement("script");
    script.src = src;
    script.async = false; // the shell before the tabs
    document.body.appendChild(script);
  });

  if (window.GameTutorial) {
    GameTutorial.init(herdTutorialSteps(),{ gameId: "herd" });
  }
  if (window.MobileHud) {
    MobileHud.init([
      { selector: "#funds-display" },
      { selector: "#herd-display" },
      { selector: "#methane-display" },
    ]);
  }
}
main();
