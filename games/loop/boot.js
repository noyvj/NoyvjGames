// Boot: load Pyodide, write the shared info page and every loop_*.py module into Pyodide's file system, then run
// game.py (the entry point), which imports them. Add a new Python module to LOOP_PY_MODULES below (and to sw.js and
// offline-manifest.json) or the page cannot import it.
const LOOP_PY_MODULES = [
  "loop_rules.py",
  "loop_crewrules.py",
  "loop_model.py",
  "loop_runstate.py",
  "loop_bridge.py",
  "loop_best_ghost.py",
  "loop_career.py",
  "loop_lab.py",
  "loop_ledger.py",
  "loop_messages.py",
  "loop_info_panel.py",
  "loop_achievements.py",
  "loop_effects.py",
  "loop_changelog.py",
  "loop_readouts.py",
  "loop_visual_maps.py",
  "loop_sparklines.py",
  "loop_summaries.py",
  "loop_assist.py",
  "loop_planner.py",
  "loop_ghost_codes.py",
  "loop_narrator.py",
  "loop_cards.py",
  "loop_franchise.py",
  "loop_landfill.py",
  "loop_daily.py",
  "loop_puzzles.py",
  "loop_weekly.py",
  "loop_autopilot.py",
  "loop_runoptions.py",
  "loop_slots.py",
  "loop_juggle.py",
  "loop_savegame.py",
  "loop_renderer.py",
  "loop_history.py",
  "loop_handlers.py",
  "loop_loading.py",
  "loop_slotactions.py",
  "loop_watch.py",
  "loop_ringtools.py",
  "loop_city.py",
  "loop_more.py",
];

// GH-22: when the Material cards panel is first opened, read each material's summary from Wikipedia (CORS open) and
// redraw; a failed read keeps the dated snapshot facts.
function wireMaterialCards(pyodide) {
  const panel = document.getElementById("cards-panel");
  if (!panel) return;
  panel.addEventListener("toggle", function once(event) {
    if (!event.target.open) return;
    event.target.removeEventListener("toggle", once);
    const data = JSON.parse(window.MATERIALS_JSON || '{"materials": []}');
    const reads = data.materials.map((m) => fetch(m.api)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((j) => [m.material, String(j.extract || "").split(/(?<=[.!?])\s+(?=[A-Z])/).slice(0, 2).join(" ")])
      .catch(() => null));
    Promise.all(reads).then((pairs) => {
      const facts = {};
      pairs.filter(Boolean).forEach(([name, text]) => { if (text) facts[name] = text; });
      if (Object.keys(facts).length) {
        window.MATERIALS_LIVE = JSON.stringify({ date: new Date().toISOString().slice(0, 10), facts });
        pyodide.globals.get("render")();
      }
    });
  });
}

// H-24: the "next up" chip under the toolbar. loop_achievements.py sends the list on every redraw.
window.loopNextUp = function (text) {
  if (window.NoyvjNextUp) window.NoyvjNextUp.show("#next-up-chip", JSON.parse(text), { opens: "#achievements-toggle-button" });
};

// AN-17: the difficulty choice (shared/difficulty.js). Page only: the chain, scores and records are the same on all three.
const LOOP_DIFFICULTY_TEXT = {
  easy: "A tip under Assist says how much new material this cycle still needs and what it costs. It does not tag your chain.",
  normal: "The game as designed.",
  hard: "No funds-per-unit and supply lines under the investments: work out the best buy yourself.",
};

function loopApplyDifficulty() {
  document.documentElement.setAttribute("data-loop-difficulty", window.NoyvjDifficulty.get("loop"));
  const render = window.pyodide && window.pyodide.globals.get("render");
  if (render) render();
}

if (window.NoyvjDifficulty) {
  window.NoyvjDifficulty.mount("#difficulty-slot", { game: "loop", collapsible: true, descriptions: LOOP_DIFFICULTY_TEXT });
  window.NoyvjDifficulty.onChange(function (change) { if (change.game === "loop") loopApplyDifficulty(); });
  document.documentElement.setAttribute("data-loop-difficulty", window.NoyvjDifficulty.get("loop"));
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
  await Promise.all(LOOP_PY_MODULES.map(async (name) => {
    const moduleSource = await (await fetch(name)).text();
    pyodide.FS.writeFile(name, moduleSource, { encoding: "utf8" });
  }));
  // Shared info-page widget (see shared/info_page.py) -- written into
  // Pyodide's virtual filesystem before game.py runs so `import
  // info_page` resolves normally, same pattern as Continuum's
  // ENGINE_MODULES loop.
  const infoPageSource = await (await fetch("../../shared/info_page.py")).text();
  pyodide.FS.writeFile("info_page.py", infoPageSource, { encoding: "utf8" });
  // FY-7: the shared run code (shared/run_code.py, which needs seed.py next to it) carries ghost codes; skill_tree.py
  // holds the Loop Lab's rules (GH-4).
  for (const name of ["seed.py", "run_code.py", "skill_tree.py"]) {
    pyodide.FS.writeFile(name, await (await fetch("../../shared/" + name)).text(), { encoding: "utf8" });
  }
  // Z-3d1: the shared best-run ghost (shared/ghost.py): the Past chains graph's faint dashed best-chain line is built through it.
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
  // GH-22: the dated Wikipedia snapshot behind the material cards (Python reads it, else the file itself).
  window.MATERIALS_JSON = await fetch("data/materials.json").then((response) => (response.ok ? response.text() : undefined));
  // FY-D6: the shared weekly challenge (shared/weekly.py, and shared/weekly.js loaded above).
  pyodide.FS.writeFile("weekly.py", await (await fetch("../../shared/weekly.py")).text(), { encoding: "utf8" });
  await weeklyReady;
  pyodide.runPython("import importlib; importlib.invalidate_caches()"); // files written just now must all be importable
  await pyodide.runPythonAsync(code);
  wireMaterialCards(pyodide);
  // R4-PL: the More to do panel (robot crew and the rest), added after the game so the page is ready.
  ["more-panel.js", "more.js"].forEach((src) => {
    const script = document.createElement("script");
    script.src = src;
    script.async = false; // the shell before the tabs
    document.body.appendChild(script);
  });
  if (window.LoopDaily) window.LoopDaily.mount(pyodide); // GH-7: the "Today's run" button

  if (window.GameTutorial) {
    GameTutorial.init(loopTutorialSteps(), { gameId: "loop" });
  }
  if (window.LoopDock) window.LoopDock.init(); // H-11: the three-tab bottom dock on narrow screens
  if (window.MobileHud) {
    MobileHud.init([
      { selector: "#cycle-display", label: "" },
      { selector: "#funds-display", label: "" },
      { selector: "#circular-fraction-display", label: "" },
      { selector: "#damage-display", label: "" },
    ]);
  }
}
main();
