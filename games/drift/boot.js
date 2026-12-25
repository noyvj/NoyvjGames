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
  "drift_servicebook.py",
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

// Python the page writes into Pyodide's filesystem before game.py runs. The shared five: the info-page widget, the
// weekly challenge (Z-6), the best-run ghost (Z-3e4), the skill-tree rules (GI-9) and the seeded generator (GI-12).
const DRIFT_SHARED_PY = [
  "../../shared/info_page.py",
  "../../shared/weekly.py",
  "../../shared/ghost.py",
  "../../shared/skill_tree.py",
  "../../shared/seed.py",
];

const fetchText = (url) => fetch(url).then((response) => response.text());

async function main() {
  // Every file is asked for at once, alongside Pyodide itself, so the slowest one sets the wait and not their sum.
  const files = [...DRIFT_SHARED_PY, ...DRIFT_PY_MODULES];
  const [pyodide, sources, achievementsJson, changelogJson, code] = await Promise.all([
    loadPyodide(),
    Promise.all(files.map(fetchText)),
    fetchText("achievements.json"),
    fetchText("changelog.json"),
    fetchText("game.py"),
  ]);
  window.pyodide = pyodide; // exposed for the save/load bridge below
  files.forEach((url, i) => pyodide.FS.writeFile(url.split("/").pop(), sources[i], { encoding: "utf8" }));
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
