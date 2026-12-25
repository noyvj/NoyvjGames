// Boot: load Pyodide, write the shared Python helpers and every trade_*.py module into Pyodide's file system, then
// run game.py (the entry point), which imports them. Add a new Python module to TRADE_PY_MODULES below (and to
// sw.js and offline-manifest.json) or the page cannot import it. Keep the list in dependency order; it must match
// _PART_NAMES in game.py (a test checks both against the .py files on disk).
const TRADE_PY_MODULES = [
  "trade_runstate.py",
  "trade_rules.py",
  "trade_records.py",
  "trade_charter.py",
  "trade_uikit.py",
  "trade_colony.py",
  "trade_research.py",
  "trade_album_data.py",
  "trade_keepsakes.py",
  "trade_mapdraw.py",
  "trade_effects.py",
  "trade_market.py",
  "trade_hub.py",
  "trade_blueprints.py",
  "trade_captains.py",
  "trade_ships.py",
  "trade_crew.py",
  "trade_founding.py",
  "trade_guild.py",
  "trade_weather.py",
  "trade_blackout.py",
  "trade_crises.py",
  "trade_expedition.py",
  "trade_meridian.py",
  "trade_exchange.py",
  "trade_cartel.py",
  "trade_ghost.py",
  "trade_orders.py",
  "trade_chain_rules.py",
  "trade_chain_logic.py",
  "trade_panels_fleet.py",
  "trade_panels_systems.py",
  "trade_album_ui.py",
  "trade_night.py",
  "trade_mapview.py",
  "trade_achievements.py",
  "trade_summary.py",
  "trade_charter_ui.py",
  "trade_chain_ui.py",
  "trade_weekly.py",
  "trade_modes.py",
  "trade_savestate.py",
  "trade_loadparts.py",
  "trade_sandbox.py",
  "trade_renderer.py",
  "trade_loading.py",
  "trade_bridge.py",
  "trade_handlers_core.py",
  "trade_handlers_features.py",
  "trade_handlers_modes.py",
  "trade_tick.py",
  "trade_watch.py",
  "trade_setup.py",
];

// AN-17: the difficulty choice (shared/difficulty.js). Easy adds a tip, Hard is the existing Blackout mode, so the
// choice and the Blackout switch are kept in step (Blackout, saved with the game, is the truth once a game is loaded).
const TE_DIFFICULTY_TEXT = {
  easy: "A tip under Needs at a glance names the colony that is worst supplied and what its good sells for.",
  normal: "The game as designed.",
  hard: "Turns on Blackout: the map goes dark, sparklines hide and prices show as ranges until you buy the information back. The economy does not change. Kept on from the first sale to the endgame, it is a Dark Run.",
};

function teSetupDifficulty(pyodide) {
  const api = window.NoyvjDifficulty;
  const button = document.getElementById("blackout-toggle-button");
  if (!api || !button) return;
  pyodide.runPython("from trade_blackout import set_blackout, blackout_lock_reason\nfrom trade_renderer import render");
  const level = () => api.get("trade-empire");
  const blackoutOn = () => button.getAttribute("aria-pressed") === "true";
  const apply = () => pyodide.runPython(`set_blackout(${level() === "hard" ? "True" : "False"})\nrender()`);
  let ui = null;
  function follow() {
    if (blackoutOn() && level() !== "hard") api.set("trade-empire", "hard", { force: true });
    else if (!blackoutOn() && level() === "hard") api.set("trade-empire", "normal", { force: true });
    if (ui) ui.refresh();
  }
  if (level() === "hard") apply();
  else pyodide.runPython("render()");
  follow();
  ui = api.mount("#difficulty-slot", {
    game: "trade-empire",
    collapsible: true,
    descriptions: TE_DIFFICULTY_TEXT,
    canChange: () => {
      const reason = pyodide.runPython("blackout_lock_reason()");
      return reason ? { allowed: false, reason: reason } : true;
    },
  });
  api.onChange((change) => {
    if (change.game !== "trade-empire") return;
    if ((change.level === "hard") !== blackoutOn()) apply();
    else pyodide.runPython("render()");
  });
  new MutationObserver(follow).observe(button, { attributes: true, attributeFilter: ["aria-pressed", "disabled"] });
}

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
  await Promise.all(TRADE_PY_MODULES.map(async (name) => {
    const moduleSource = await (await fetch(name)).text();
    pyodide.FS.writeFile(name, moduleSource, { encoding: "utf8" });
  }));
  // ACHIEVEMENTS-SYSTEM-DESIGN.md's loading contract: fetch the static
  // catalog and hand it to Python as a window global *before* game.py
  // runs, same pattern SOL (the reference integration) established.
  // Shared seeded-run helper (shared/seed.py, Z-1): game.py's `import seed` resolves from Pyodide's filesystem.
  const seedSource = await (await fetch("../../shared/seed.py")).text();
  pyodide.FS.writeFile("seed.py", seedSource, { encoding: "utf8" });
  // Z-3e5: shared best-charter ghost (shared/ghost.py): one credits number per tick is recorded and compared through it.
  const ghostSource = await (await fetch("../../shared/ghost.py")).text();
  pyodide.FS.writeFile("ghost.py", ghostSource, { encoding: "utf8" });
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
  teSetupDifficulty(pyodide);

  if (window.GameTutorial) {
    GameTutorial.init(window.TRADE_EMPIRE_PC_TUTORIAL_STEPS || TRADE_EMPIRE_TUTORIAL_STEPS, { gameId: "trade-empire" });
  }
  if (window.MobileHud) {
    MobileHud.init([
      { selector: "#profit-display", label: "" },
      { selector: "#automation-slots-display", label: "" },
    ]);
  }
  if (window.MobileDock) {
    MobileDock.init("#mobile-needs-strip");
  }
}
main();
