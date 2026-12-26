// Boot: load Pyodide, write the shared Python helpers and every tide_*.py module into Pyodide's file system, then
// run game.py (the entry point), which imports them. Add a new Python module to TIDE_PY_MODULES below (and to
// sw.js and offline-manifest.json) or the page cannot import it. Keep the list in dependency order; it must match
// _PART_NAMES in game.py (a test checks both against the .py files on disk).
const TIDE_PY_MODULES = [
  "tide_rules.py",
  "tide_runstate.py",
  "tide_coasts.py",
  "tide_trialdata.py",
  "tide_bridge.py",
  "tide_prefs.py",
  "tide_keep.py",
  "tide_model_town.py",
  "tide_model_economy.py",
  "tide_model_extras.py",
  "tide_stories.py",
  "tide_model_coast.py",
  "tide_model_season.py",
  "tide_coastline.py",
  "tide_library.py",
  "tide_ghost.py",
  "tide_graphs.py",
  "tide_panels.py",
  "tide_achievements.py",
  "tide_ticker.py",
  "tide_runcode.py",
  "tide_libraryview.py",
  "tide_daily.py",
  "tide_almanac.py",
  "tide_chrome.py",
  "tide_controls.py",
  "tide_readouts.py",
  "tide_seasonflow.py",
  "tide_flavour.py",
  "tide_scene.py",
  "tide_catch.py",
  "tide_reef.py",
  "tide_rivals.py",
  "tide_trials.py",
  "tide_charter.py",
  "tide_boards.py",
  "tide_workshop.py",
  "tide_events.py",
  "tide_savestate.py",
  "tide_sec_works.py",
  "tide_harbour.py",
  "tide_art.py",
  "tide_shelves.py",
  "tide_radio.py",
  "tide_friend.py",
  "tide_warden.py",
  "tide_residents.py",
  "tide_routine.py",
  "tide_rescue.py",
  "tide_wreck.py",
  "tide_weekly.py",
  "tide_renderer.py",
  "tide_loading.py",
  "tide_actions.py",
  "tide_handlers.py",
  "tide_watch.py",
  "tide_views.py",
];

// LZ-4: the puzzle shed, two harbour views and the specimen jars' facts are lazy packs (modules.json), fetched the first
// time their group is opened. coast-build.js fetches the phone layout the same way on a phone-sized screen.
const TIDE_GROUP_PACKS = {
  puzzles: ["puzzle-bench", "puzzle-acid", "puzzle-beach", "puzzle-lens", "puzzle-flags", "puzzle-gears", "puzzle-mystery",
    "puzzle-charts"],
  views: ["view-section", "view-coast3d"],
  shelves: ["shelf-specimens", "shelf-boatyard"],
};

function tideCall(name, ...args) {
  const fn = window.pyodide.globals.get(name);
  try { return fn(...args); } finally { fn.destroy(); }
}

// Silent when it works; a failure shows the loader's own card with "Try again". A loaded pack joins the running game
// (adopt_part in game.py) and its panels are drawn. Asking twice is harmless.
function tideLoadPart(id) {
  return NoyvjPacks.load(id, { ui: false }).catch(() => NoyvjPacks.load(id)).then((got) => {
    const pack = NoyvjPacks.info(id);
    if (pack.kind === "json") window.SPECIMENS_JSON = JSON.stringify(got); // tide_shelves.py reads it from here
    else if (!tideCall("adopt_part", pack.url.replace(/\.py$/, ""))) throw new Error("pack not adopted: " + id);
    tideCall("render_harbour");
  });
}

async function tideOpenGroup(group, ids) {
  if (!window.NoyvjPacks || group.dataset.loaded) return;
  let wait = group.querySelector(".harbour-wait");
  if (!wait) {
    wait = document.createElement("p");
    wait.className = "comparison-message harbour-wait";
    wait.setAttribute("role", "status");
    group.querySelector("summary").after(wait);
  }
  wait.textContent = "Opening\u2026";
  const results = await Promise.allSettled(ids.map(tideLoadPart));
  if (results.every((result) => result.status === "fulfilled")) {
    group.dataset.loaded = "true";
    wait.remove();
  } else {
    wait.textContent = "Some of this could not be loaded. Close this section and open it again to try again.";
  }
}

document.addEventListener("toggle", (event) => {
  const match = /^harbour-group-(puzzles|views|shelves)$/.exec(event.target.id || "");
  if (match && event.target.open) tideOpenGroup(event.target, TIDE_GROUP_PACKS[match[1]]);
}, true);

// AN-17: the difficulty choice (shared/difficulty.js). Page only: the settlement, scores and achievements are the same on
// all three. Harder Lag stays its own switch, since it changes a rule.
const TIDE_DIFFICULTY_TEXT = {
  easy: "A tip under the readouts says what to watch next season.",
  normal: "The game as designed.",
  hard: "No next-season forecast, no before-you-buy funds line and no affordability list. For a longer delay too, see Harder Lag.",
};

function tideApplyDifficulty() {
  document.documentElement.setAttribute("data-tide-difficulty", window.NoyvjDifficulty.get("tide"));
  const render = window.pyodide && window.pyodide.globals.get("render");
  if (render) render();
}

if (window.NoyvjDifficulty) {
  window.NoyvjDifficulty.mount("#difficulty-slot", { game: "tide", collapsible: true, descriptions: TIDE_DIFFICULTY_TEXT });
  window.NoyvjDifficulty.onChange(function (change) { if (change.game === "tide") tideApplyDifficulty(); });
  document.documentElement.setAttribute("data-tide-difficulty", window.NoyvjDifficulty.get("tide"));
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
  await Promise.all(TIDE_PY_MODULES.map(async (name) => {
    const moduleSource = await (await fetch(name)).text();
    pyodide.FS.writeFile(name, moduleSource, { encoding: "utf8" });
  }));
  // Shared info-page widget (see shared/info_page.py) -- written into
  // Pyodide's virtual filesystem before game.py runs so `import
  // info_page` resolves normally, same pattern as Continuum's
  // ENGINE_MODULES loop.
  const infoPageSource = await (await fetch("../../shared/info_page.py")).text();
  pyodide.FS.writeFile("info_page.py", infoPageSource, { encoding: "utf8" });
  // D-3 / GD-5: the shared run-code and seed modules (run_code.py needs seed.py next to it).
  // Z-3d2: ghost.py is the shared best-run ghost (the graph's faint dashed best-run line is built through it); skill_tree.py holds the Harbor Charter's tree rules.
  for (const f of ["seed.py", "run_code.py", "ghost.py", "skill_tree.py"]) {
    const src = await (await fetch("../../shared/" + f)).text();
    pyodide.FS.writeFile(f, src, { encoding: "utf8" });
  }
  // Achievements (ACHIEVEMENTS-SYSTEM-DESIGN.md): fetched alongside
  // game.py and handed in as a window global before it runs, same
  // contract SOL's reference integration established -- see
  // _read_achievements_json() in game.py.
  const [achievementsJson, changelogJson, code] = await Promise.all([
    fetch("achievements.json").then((response) => response.text()),
    fetch("changelog.json").then((response) => response.text()),
    fetch("game.py").then((response) => response.text()),
  ]);
  window.ACHIEVEMENTS_JSON = achievementsJson;
  window.CHANGELOG_JSON = changelogJson;
  window.SEA_LEVEL_JSON = await fetch("data/sea_level_pathways.json").then((response) => (response.ok ? response.text() : undefined));
  // FY-D6: the shared weekly challenge (shared/weekly.py, and shared/weekly.js loaded above).
  pyodide.FS.writeFile("weekly.py", await (await fetch("../../shared/weekly.py")).text(), { encoding: "utf8" });
  await weeklyReady;
  pyodide.runPython("import importlib; importlib.invalidate_caches()"); // files written just now must all be importable
  await pyodide.runPythonAsync(code);

  if (window.GameTutorial) {
    GameTutorial.init(window.TIDE_PC_TUTORIAL_STEPS || TIDE_TUTORIAL_STEPS, { gameId: "tide" });
  }
  if (window.MobileHud) {
    MobileHud.init([
      { selector: "#funds-display", label: "" },
      { selector: "#acidity-display", label: "" },
      { selector: "#fish-yield-display", label: "" },
    ]);
  }
  if (window.MobileDock) {
    // D1: dock the investments panel + Advance Season button to the
    // bottom of the viewport on mobile, same shared/mobile-dock.js
    // mechanism as Grid/Canopy/Aftermath/Trade Empire/Champ de Mots.
    MobileDock.init("#actions-dock");
  }
}
main();
