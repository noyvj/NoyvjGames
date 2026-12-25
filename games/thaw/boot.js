// Boot: load Pyodide, write the shared Python helpers and every thaw_*.py module into Pyodide's file system, then
// run game.py (the entry point), which imports them. Add a new Python module to THAW_PY_MODULES below (and to
// sw.js and offline-manifest.json) or the page cannot import it. Keep the list in dependency order; it must match
// _PART_NAMES in game.py (a test checks both against the .py files on disk).
const THAW_PY_MODULES = [
  "thaw_runstate.py",
  "thaw_rules.py",
  "thaw_coldcase.py",
  "thaw_model.py",
  "thaw_bridge.py",
  "thaw_station.py",
  "thaw_sciencelog.py",
  "thaw_presets.py",
  "thaw_graphs.py",
  "thaw_mechanics.py",
  "thaw_records.py",
  "thaw_achievements.py",
  "thaw_scientist.py",
  "thaw_panels.py",
  "thaw_readouts.py",
  "thaw_runs.py",
  "thaw_views.py",
  "thaw_saveparts.py",
  "thaw_timeline.py",
  "thaw_flavour.py",
  "thaw_pace.py",
  "thaw_settingscode.py",
  "thaw_events.py",
  "thaw_stabilise.py",
  "thaw_challenge.py",
  "thaw_survey.py",
  "thaw_director.py",
  "thaw_share.py",
  "thaw_story.py",
  "thaw_setup.py",
  "thaw_report.py",
  "thaw_savestate.py",
  "thaw_weekly.py",
  "thaw_renderer.py",
  "thaw_loading.py",
  "thaw_handlers.py",
  "thaw_desk.py",
];

// Z-6: the weekly challenge card (shared/weekly.js) and its schedule, loaded while Pyodide starts; a page without them just has none.
const weeklyReady = new Promise((resolve) => {
  const tag = document.createElement("script");
  tag.src = "../../shared/weekly.js";
  tag.onload = () => (window.NoyvjWeekly ? window.NoyvjWeekly.load().then(resolve, resolve) : resolve());
  tag.onerror = () => resolve();
  document.head.appendChild(tag);
});

// AN-17 (shared/difficulty.js): Hard is the game's own hard mode (GG-23, which only hides previews and locks at round 1);
// Easy writes the next-round preview out on the page (thaw_renderer.py). No number, medal bar or save field changes.
function thawWatchDifficulty() {
  const api = window.NoyvjDifficulty;
  const button = document.getElementById("hard-mode-toggle-button");
  if (!api || !button) return;
  const ui = api.mount("#difficulty-slot", {
    game: "thaw", collapsible: true,
    descriptions: {
      easy: "The next-round preview is written out under Advance Round.",
      normal: "The game as designed. Hard mode is your own choice.",
      hard: "Hard mode: no next-round preview, forecast numbers or forecast planner. It can only change before round 1, so mid-run it waits for a new game.",
    },
    note: "Easy and Hard change only the help you see: no number, medal or achievement changes. " +
      "The presets under Run setup are separate and do change the rules.",
  });
  if (window.NOYVJ_LAYOUT === "pc" && ui) ui.element.querySelector("details").open = false; // the Desktop page does not scroll
  function setHardMode(want) {
    if (!button.disabled && (button.textContent === "Hard mode: on") !== want) button.click();
  }
  api.onChange(function (d) {
    if (d.game !== "thaw") return;
    if (d.level === "hard" || d.previous === "hard") setHardMode(d.level === "hard");
    window.pyodide.globals.get("render")();
  });
  if (api.get("thaw") === "hard") setHardMode(true);
}

// LZ-4: the More to do panel (drone fleet and the rest) is a set of lazy packs (modules.json): a plain button stands in
// for it, and nothing else of it is fetched until that button is pressed. A failed pack leaves the game and the save
// alone, shows the loader's Try again card, and the button can be pressed again.
function thawMountMore(pyodide) {
  const status = document.getElementById("status");
  if (!status || !window.NoyvjPacks) return;
  const strip = document.createElement("div");
  strip.id = "more-stub";
  strip.className = "more-strip";
  const button = document.createElement("button");
  button.type = "button";
  button.className = "secondary more-open";
  button.textContent = "More to do";
  button.setAttribute("aria-haspopup", "dialog");
  strip.appendChild(button);
  status.insertBefore(strip, status.firstChild);
  let busy = false;
  button.addEventListener("click", async () => {
    if (busy) return;
    busy = true;
    button.setAttribute("aria-busy", "true");
    try {
      await Promise.all(["more-engine", "more-style", "more-panel"].map((id) => window.NoyvjPacks.load(id)));
      // the ice cores are the one optional part: without them the archive says it could not load
      const cores = await window.NoyvjPacks.load("more-cores").catch(() => null);
      if (cores) window.ICE_CORES_JSON = JSON.stringify(cores);
      pyodide.runPython("import thaw_more\nglobals().update({name: getattr(thaw_more, name) for name in thaw_more.PAGE_NAMES})");
      await window.NoyvjPacks.load("more-tabs"); // replaces this button with the panel's own launcher
      const launcher = document.querySelector(".more-strip .more-open");
      if (launcher) launcher.focus(); // closing the panel returns here
      if (window.ThawMore) window.ThawMore.open();
    } catch (error) {
      // the loader has already said what went wrong
    } finally {
      busy = false;
      button.removeAttribute("aria-busy");
    }
  });
}

async function main() {
  const pyodide = await loadPyodide();
  window.pyodide = pyodide; // exposed for the save/load bridge below
  // Z-6: the shared weekly challenge (shared/weekly.py, and shared/weekly.js loaded above): this game's modifiers are difficulty presets.
  const weeklySource = await (await fetch("../../shared/weekly.py")).text();
  pyodide.FS.writeFile("weekly.py", weeklySource, { encoding: "utf8" });
  // game.py imports these (see the list at the top of this file); same fetch-then-writeFile pattern as Continuum's ENGINE_MODULES.
  await Promise.all(THAW_PY_MODULES.map(async (name) => {
    const moduleSource = await (await fetch(name)).text();
    pyodide.FS.writeFile(name, moduleSource, { encoding: "utf8" });
  }));
  // Shared info-page widget (see shared/info_page.py) -- written into
  // Pyodide's virtual filesystem before game.py runs so `import
  // info_page` resolves normally, same pattern as Continuum's
  // ENGINE_MODULES loop.
  const infoPageSource = await (await fetch("../../shared/info_page.py")).text();
  pyodide.FS.writeFile("info_page.py", infoPageSource, { encoding: "utf8" });
  // Shared narrative-log widget (Z11, see shared/narrative_log.py) --
  // same fetch-then-writeFile pattern as info_page.py above, so
  // game.py's `import narrative_log` resolves. G19's scientist's log
  // reuses this component's append-and-cap bookkeeping (its own
  // rendering stays bespoke -- see the CLAUDE.md build note for why).
  const narrativeLogSource = await (await fetch("../../shared/narrative_log.py")).text();
  pyodide.FS.writeFile("narrative_log.py", narrativeLogSource, { encoding: "utf8" });
  // G-8: challenge codes are the shared run code (shared/run_code.py, which needs seed.py next to it).
  for (const name of ["seed.py", "run_code.py"]) {
    pyodide.FS.writeFile(name, await (await fetch("../../shared/" + name)).text(), { encoding: "utf8" });
  }
  // Z-3e3: the shared best-run ghost (shared/ghost.py): Region A's pace line and its sentence are built through it.
  const ghostSource = await (await fetch("../../shared/ghost.py")).text();
  pyodide.FS.writeFile("ghost.py", ghostSource, { encoding: "utf8" });
  // "What's New" changelog (K16, planning/TODO.md) -- same fetch
  // convention as achievements.json above.
  const [achievementsJson, changelogJson, code] = await Promise.all([
    fetch("achievements.json").then((response) => response.text()),
    fetch("changelog.json").then((response) => response.text()),
    fetch("game.py").then((response) => response.text()),
  ]);
  window.ACHIEVEMENTS_JSON = achievementsJson;
  window.CHANGELOG_JSON = changelogJson;
  await weeklyReady;
  pyodide.runPython("import importlib; importlib.invalidate_caches()"); // files written just now must all be importable
  await pyodide.runPythonAsync(code);
  thawWatchDifficulty();
  thawMountMore(pyodide); // R4-PT, added after the game so the page is ready

  if (window.GameTutorial) {
    GameTutorial.init(window.THAW_PC_TUTORIAL_STEPS || THAW_TUTORIAL_STEPS, { gameId: "thaw" });
  }
  if (window.MobileHud) {
    MobileHud.init([
      { selector: "#funds-display", label: "Funds" },
      { selector: "#temperature-display", label: "Temp" },
    ]);
  }
}
main();
