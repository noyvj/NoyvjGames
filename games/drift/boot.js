// Boot: load Pyodide, write the shared Python helper and every drift_*.py module into Pyodide's file system, then
// run game.py (the entry point), which imports them. Add a new Python module to DRIFT_PY_MODULES below (and to
// sw.js and offline-manifest.json) or the page cannot import it. Keep the list in dependency order; it must match
// _PART_NAMES in game.py (a test checks both against the .py files on disk).
const DRIFT_PY_MODULES = [
  "drift_runstate.py",
  "drift_rules.py",
  "drift_civics.py",
  "drift_model_region.py",
  "drift_regional.py",
  "drift_trendgraph.py",
  "drift_visuals.py",
  "drift_messages.py",
  "drift_achievements.py",
  "drift_pages.py",
  "drift_ledger.py",
  "drift_desktop.py",
  "drift_calendar.py",
  "drift_collection.py",
  "drift_undo.py",
  "drift_regionweek.py",
  "drift_tiers.py",
  "drift_archive.py",
  "drift_plans.py",
  "drift_assist.py",
  "drift_scenario.py",
  "drift_settings.py",
  "drift_loading.py",
  "drift_report.py",
  "drift_ghost.py",
  "drift_newsview.py",
  "drift_seasons.py",
  "drift_grants.py",
  "drift_advisors.py",
  "drift_decisions.py",
  "drift_community.py",
  "drift_legacy.py",
  "drift_mentor.py",
  "drift_dual.py",
  "drift_extras.py",
  "drift_weekly.py",
  "drift_slots.py",
  "drift_renderer.py",
  "drift_handlers.py",
  "drift_savestate.py",
  "drift_slotswitch.py",
];

// LZ-4: optional parts stay out of the first load. Content packs are listed in modules.json and fetched by
// shared/lazy-packs.js, which is itself only fetched when a pack is first asked for.
let packLoader = null;
function driftPackLoader() {
  if (!packLoader) {
    packLoader = new Promise((resolve, reject) => {
      const tag = document.createElement("script");
      tag.src = "../../shared/lazy-packs.js";
      tag.onload = () => {
        window.NoyvjPacks.register({ game: "drift", manifest: "modules.json" });
        resolve(window.NoyvjPacks);
      };
      tag.onerror = () => { packLoader = null; tag.remove(); reject(new Error("The loader could not be fetched.")); };
      document.body.appendChild(tag);
    });
  }
  return packLoader;
}
window.driftLoadPack = (id) => {
  const done = (ok) => window.pyodide.globals.get("district_pack_loaded")(ok);
  driftPackLoader().then((packs) => packs.load(id)).then(() => done(true), () => done(false));
};

// R4-DRMO: the phone layout is only fetched on a phone-width screen (and never on the Desktop page).
(function () {
  if (window.NOYVJ_LAYOUT === "pc") return;
  const narrow = window.matchMedia("(max-width: 600px)");
  let asked = false;
  function load() {
    if (asked || !narrow.matches) return;
    asked = true;
    const tag = document.createElement("script");
    tag.src = "phone.js";
    tag.onerror = () => { asked = false; tag.remove(); };
    document.body.appendChild(tag);
  }
  load();
  narrow.addEventListener("change", load);
})();

// Z-6: the weekly challenge card (shared/weekly.js) and its schedule, loaded while Pyodide starts; a page without them just has none.
const weeklyReady = new Promise((resolve) => {
  const tag = document.createElement("script");
  tag.src = "../../shared/weekly.js";
  tag.onload = () => (window.NoyvjWeekly ? window.NoyvjWeekly.load().then(resolve, resolve) : resolve());
  tag.onerror = () => resolve();
  document.head.appendChild(tag);
});

// AN-17 (shared/difficulty.js): Easy adds a capacity tip (drift_assist.py), Hard leaves out the forecast and ROI boxes
// (style-3-panels.css). Page only: no number, medal or save field changes. Legacy's Hard Mode is a separate rules option.
function driftWatchDifficulty() {
  const api = window.NoyvjDifficulty;
  if (!api) return;
  const ui = api.mount("#difficulty-slot", {
    game: "drift", collapsible: true,
    descriptions: {
      easy: "A tip says how much more capacity would cover everyone expected. It does not tag your run.",
      normal: "The game as designed.",
      hard: "No capacity planning forecast and no investment return box: judge the next rounds yourself.",
    },
    note: "Easy and Hard change only the help you see: no number, best or achievement changes. " +
      "Difficulty tiers and Legacy's Hard Mode are separate and do change the rules.",
  });
  if (window.NOYVJ_LAYOUT === "pc" && ui) ui.element.querySelector("details").open = false; // the Desktop page does not scroll
  function mark() { document.documentElement.setAttribute("data-drift-difficulty", api.get("drift")); }
  api.onChange(function (d) {
    if (d.game !== "drift") return;
    mark();
    window.pyodide.globals.get("render")();
  });
  mark();
}

async function main() {
  const pyodide = await loadPyodide();
  window.pyodide = pyodide; // exposed for the save/load bridge below
  // Shared info-page widget (see shared/info_page.py) -- written into
  // Pyodide's virtual filesystem before game.py runs so `import
  // info_page` resolves normally, same pattern as Continuum's
  // ENGINE_MODULES loop.
  const infoPageSource = await (await fetch("../../shared/info_page.py")).text();
  pyodide.FS.writeFile("info_page.py", infoPageSource, { encoding: "utf8" });
  // Z-6: the shared weekly challenge (shared/weekly.py, and shared/weekly.js loaded above): this game's modifiers are difficulty tiers.
  const weeklySource = await (await fetch("../../shared/weekly.py")).text();
  pyodide.FS.writeFile("weekly.py", weeklySource, { encoding: "utf8" });
  // Z-3e4: the shared best-run ghost (shared/ghost.py): the trend graph's faint dashed best-region line is built through it.
  const ghostSource = await (await fetch("../../shared/ghost.py")).text();
  pyodide.FS.writeFile("ghost.py", ghostSource, { encoding: "utf8" });
  // GI-9: the shared skill-tree rules (the Legacy tree); the tree itself is drawn by shared/skill-tree.js via legacy.js.
  const skillTreeSource = await (await fetch("../../shared/skill_tree.py")).text();
  pyodide.FS.writeFile("skill_tree.py", skillTreeSource, { encoding: "utf8" });
  // GI-12: the shared seeded generator the Region of the Week is made from.
  const seedSource = await (await fetch("../../shared/seed.py")).text();
  pyodide.FS.writeFile("seed.py", seedSource, { encoding: "utf8" });
  // game.py imports these (see the list at the top of this file); same fetch-then-writeFile pattern as Continuum's ENGINE_MODULES.
  await Promise.all(DRIFT_PY_MODULES.map(async (name) => {
    const moduleSource = await (await fetch(name)).text();
    pyodide.FS.writeFile(name, moduleSource, { encoding: "utf8" });
  }));
  const [achievementsJson, changelogJson, code] = await Promise.all([
    fetch("achievements.json").then((response) => response.text()),
    fetch("changelog.json").then((response) => response.text()),
    fetch("game.py").then((response) => response.text()),
  ]);
  window.ACHIEVEMENTS_JSON = achievementsJson;
  window.CHANGELOG_JSON = changelogJson;
  await weeklyReady;
  await pyodide.runPythonAsync(code);
  driftWatchDifficulty();

  if (window.GameTutorial) {
    GameTutorial.init(window.DRIFT_PC_TUTORIAL_STEPS || DRIFT_TUTORIAL_STEPS, { gameId: "drift" });
  }
  if (window.MobileHud) {
    MobileHud.init([
      { selector: "#hud-round-display", label: "" },
      { selector: "#hud-strain-display", label: "Strain" },
      { selector: "#hud-wellbeing-display", label: "Wellbeing" },
    ]);
  }
}
main();
