// Boot: load Pyodide, write the shared Python helpers and every aftermath_*.py module into Pyodide's file system, then
// run game.py (the entry point), which imports them. Add a new Python module to AFTERMATH_PY_MODULES below (and to
// sw.js and offline-manifest.json) or the page cannot import it. Keep the list in dependency order; it must match
// _PART_NAMES in game.py less the lazy packs (a test checks both against the .py files on disk).
const AFTERMATH_PY_MODULES = [
  "aftermath_runstate.py",
  "aftermath_rules.py",
  "aftermath_variants.py",
  "aftermath_extrasdata.py",
  "aftermath_custom.py",
  "aftermath_citizens.py",
  "aftermath_mutation.py",
  "aftermath_boss.py",
  "aftermath_gauntlet.py",
  "aftermath_mystery.py",
  "aftermath_districts.py",
  "aftermath_persist.py",
  "aftermath_skilltree.py",
  "aftermath_bonuses.py",
  "aftermath_achievements.py",
  "aftermath_pastruns.py",
  "aftermath_panels.py",
  "aftermath_codex.py",
  "aftermath_runview.py",
  "aftermath_tools.py",
  "aftermath_challenges.py",
  "aftermath_skillmap.py",
  "aftermath_chronicle.py",
  "aftermath_flourish.py",
  "aftermath_monuments.py",
  "aftermath_reel.py",
  "aftermath_model_run.py",
  "aftermath_gauntletui.py",
  "aftermath_mysteryui.py",
  "aftermath_districtsui.py",
  "aftermath_runoptions.py",
  "aftermath_eventactions.py",
  "aftermath_weekly.py",
  "aftermath_renderer.py",
  "aftermath_profiles.py",
  "aftermath_actions.py",
  "aftermath_savestate.py",
  "aftermath_handlers.py",
]; // aftermath_watch.py, aftermath_views.py and aftermath_extras.py are lazy packs (modules.json, LZ-4)

// Z-6: the weekly challenge card (shared/weekly.js) and its schedule, loaded while Pyodide starts; a page without them just has none.
const weeklyReady = new Promise((resolve) => {
  const tag = document.createElement("script");
  tag.src = "../../shared/weekly.js";
  tag.onload = () => (window.NoyvjWeekly ? window.NoyvjWeekly.load().then(resolve, resolve) : resolve());
  tag.onerror = () => resolve();
  document.head.appendChild(tag);
});

// LZ-4 lazy packs (modules.json). loadPack() is silent when it works; a failure shows the loader's card with "Try again".
let engineStarted;
const engineReady = new Promise((resolve) => { engineStarted = resolve; });
function loadPack(id) {
  return NoyvjPacks.load(id, { ui: false }).catch(() => NoyvjPacks.load(id));
}
// A Python pack also has to join the running game (adopt_part in game.py). Twice is harmless.
function loadPart(id) {
  return engineReady.then(() => loadPack(id)).then(() => {
    const adopt = window.pyodide.globals.get("adopt_part");
    try {
      if (!adopt(NoyvjPacks.info(id).url.replace(/\.py$/, ""))) throw new Error("pack not adopted: " + id);
    } finally { adopt.destroy(); }
  });
}
window.aftermathPacks = { load: loadPack, part: loadPart };
// The phone cards could not be downloaded: give back the room kept for them.
document.addEventListener("noyvj-pack-failed", (event) => {
  const top = document.getElementById("view-top");
  if (top && !top.children.length && /^(phone|views)-/.test(event.detail.id)) top.remove();
});

// Watch mode is a pack too: its button fetches it first, then presses on to shared/watch-mode.js.
(function () {
  const button = document.getElementById("watch-toggle-button");
  if (!button) return;
  let ready = false;
  button.addEventListener("click", (event) => {
    if (ready) return;
    event.preventDefault();
    event.stopPropagation(); // watch-mode.js listens on the document: it must not see this click yet
    loadPart("watch").then(() => {
      ready = true;
      if (window.NoyvjWatch) window.NoyvjWatch.start();
    }).catch(() => { /* the card said why; the button can be pressed again */ });
  });
})();

// The shared Python helpers game.py imports: weekly.py (Z-6), info_page.py, export_progress.py (Z8), run_code.py with the
// seed.py it needs (E-4), skill_tree.py (the skill map's rules, W-3) and ghost.py (Z-3d).
const SHARED_PY_MODULES = [
  "../../shared/weekly.py",
  "../../shared/info_page.py",
  "../../shared/export_progress.py",
  ...["seed.py", "run_code.py", "skill_tree.py", "ghost.py"].map((name) => "../../shared/" + name),
];
const fetchText = (url) => fetch(url).then((response) => response.text());

async function main() {
  // QA-4: every source is asked for at once, while Pyodide itself downloads.
  const sources = Promise.all([...AFTERMATH_PY_MODULES, ...SHARED_PY_MODULES].map(
    async (url) => [url.split("/").pop(), await fetchText(url)],
  ));
  const entry = Promise.all([fetchText("achievements.json"), fetchText("game.py")]);
  const pyodide = await loadPyodide();
  window.pyodide = pyodide; // exposed for the save/load bridge below
  for (const [name, source] of await sources) pyodide.FS.writeFile(name, source, { encoding: "utf8" });
  // The achievements catalog is handed to Python as a window global before game.py runs.
  const [achievementsJson, code] = await entry;
  window.ACHIEVEMENTS_JSON = achievementsJson;
  await weeklyReady;
  pyodide.runPython("import importlib; importlib.invalidate_caches()"); // files written just now must all be importable
  await pyodide.runPythonAsync(code);
  engineStarted();

  // LZ-4: nothing below holds up the game. The What's New list is read after it; "More to do" (R4-PA: goals,
  // keepsakes and the rest) is a lazy pack.
  fetch("changelog.json").then((response) => (response.ok ? response.text() : Promise.reject(response.status))).then((text) => {
    window.CHANGELOG_JSON = text;
    const refresh = pyodide.globals.get("refresh_changelog");
    if (refresh) { refresh(); refresh.destroy(); }
  }).catch(() => { /* no list this visit */ });
  loadPart("more-engine").then(() => loadPack("more")).catch(() => { /* the loader's card offered a retry */ });

  if (window.GameTutorial) {
    GameTutorial.init(window.AFTERMATH_PC_TUTORIAL_STEPS || AFTERMATH_TUTORIAL_STEPS, { gameId: "aftermath" });
  }
  // The phone page's own thin top strip (knowledge, resilience, resources) is view-phone.js (R4-AFMO-9).
  if (window.MobileDock && window.NOYVJ_LAYOUT !== "pc") { // the Desktop page keeps its turn controls in the side column
    // E1 (planning/TODO.md's mobile-dock rollout): docks the whole
    // Resilience/Growth/Face-Next-Event/Start-New-Run cluster as one
    // unit on mobile, same shared/mobile-dock.js mechanism Canopy's
    // #action-panel and Grid's #advance-round-button already use.
    MobileDock.init("#actions-dock");
  }
}
main();
