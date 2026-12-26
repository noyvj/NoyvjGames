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

// LZ-4: the Desktop-only views are not fetched on the Classic page (herd_desk.py is skipped below). Their scripts have to
// run while the page is still being read: they build their windows before shared/pc-shell.js frames them on
// DOMContentLoaded, and an injected script element cannot promise that, so they are written into the page here.
const HERD_IS_DESKTOP = window.NOYVJ_LAYOUT === "pc";
if (HERD_IS_DESKTOP) {
  ["pc-desk.js", "pc-compare.js", "pc-tools.js"].forEach((src) => document.write(`<script src="${src}"></scr` + `ipt>`));
}

// LZ-4: Ranch of the Week is a lazy pack (modules.json), fetched when its panel is first opened. A failed download
// leaves the game and the save alone; opening the panel again tries again.
function herdMountWeek(pyodide) {
  const panel = document.getElementById("ranch-week");
  if (!panel || !window.NoyvjPacks) return;
  let busy = false;
  let mounted = false;
  const open = async () => {
    if (!panel.open || busy || mounted) return;
    busy = true;
    try {
      await window.NoyvjPacks.load("ranch-week");
      pyodide.runPython("import herd_week\nherd_week.mount()");
      mounted = true;
    } catch (error) {
      // the loader has already said what went wrong
    } finally {
      busy = false;
    }
  };
  panel.addEventListener("toggle", open);
  open();
}

// LZ-4: the More to do panel (R4-PH) is lazy too: a plain button stands in for it. Its bookkeeping (parts for the barn
// robots, animals coming back) still runs with every round through more_state(), as it did when the panel was loaded at
// boot, and the panel loads by itself once there is something of it to see on the page (a robot or a new animal).
function herdMountMore(pyodide) {
  const gauge = document.getElementById("gauge-section");
  if (!gauge || !window.NoyvjPacks) return;
  const strip = document.createElement("div");
  strip.id = "more-stub";
  strip.className = "more-strip";
  const button = document.createElement("button");
  button.type = "button";
  button.className = "secondary more-open";
  button.textContent = "More to do";
  button.setAttribute("aria-haspopup", "dialog");
  strip.appendChild(button);
  gauge.insertBefore(strip, gauge.firstChild);

  const arrived = []; // animals noted while the panel was not loaded; more.js announces them
  window.herdMoreArrived = arrived;
  let loading = null;
  let pending = false;
  let observer = null;
  const load = (quiet) => {
    if (!loading) {
      loading = window.NoyvjPacks.load("more-tabs", quiet ? { ui: false } : {}).then(() => {
        observer.disconnect();
        strip.remove();
        return true;
      }, () => {
        loading = null;
        return false;
      });
    }
    return loading;
  };
  const note = () => {
    pending = false;
    if (!strip.isConnected) return;
    const fn = pyodide.globals.get("more_state");
    let state;
    try { state = JSON.parse(fn()); } finally { fn.destroy(); }
    arrived.push(...state.notebook.new);
    if (state.notebook.new.length || state.barn.owned) load(true);
  };
  observer = new MutationObserver(() => {
    if (pending) return;
    pending = true;
    window.setTimeout(note, 0);
  });
  ["round-display", "herd-display", "funds-display", "coupling-display"].forEach((id) => {
    const node = document.getElementById(id);
    if (node) observer.observe(node, { childList: true, characterData: true, subtree: true });
  });
  button.addEventListener("click", async () => {
    button.setAttribute("aria-busy", "true");
    const ok = await load(false);
    button.removeAttribute("aria-busy");
    if (!ok || !window.HerdMore || window.HerdMore.isOpen()) return;
    const launcher = document.querySelector(".more-strip .more-open");
    if (launcher) launcher.focus(); // closing the panel returns here
    window.HerdMore.open();
  });
  note();
}

// The shared Python helpers game.py imports: the weekly challenge (FY-D6), the info page, the real-world comparison
// chart (F15), the best-farm ghost (Z-3e) and the settings code (F-25).
const HERD_SHARED_MODULES = [
  "../../shared/weekly.py",
  "../../shared/info_page.py",
  "../../shared/comparison_chart.py",
  "../../shared/ghost.py",
  "../../shared/export_progress.py",
];

function herdFetchText(url) {
  return fetch(url).then((response) => response.text());
}

async function main() {
  // Every file is asked for at once, while Pyodide itself is still downloading, not one after another.
  const names = HERD_SHARED_MODULES.concat(HERD_PY_MODULES.filter((name) => HERD_IS_DESKTOP || name !== "herd_desk.py"));
  const modules = Promise.all(names.map(async (url) => [url.split("/").pop(), await herdFetchText(url)]));
  const data = Promise.all(["achievements.json", "changelog.json", "game.py"].map(herdFetchText));
  const pyodide = await loadPyodide();
  window.pyodide = pyodide; // exposed for the save/load bridge below
  // game.py imports these from Pyodide's file system (the list of Herd's own modules is at the top of this file).
  for (const [name, source] of await modules) pyodide.FS.writeFile(name, source, { encoding: "utf8" });
  const [achievementsJson, changelogJson, code] = await data;
  window.ACHIEVEMENTS_JSON = achievementsJson; // ACHIEVEMENTS-SYSTEM-DESIGN.md §2/§7
  window.CHANGELOG_JSON = changelogJson; // "What's New" (K16)
  await weeklyReady;
  pyodide.runPython("import importlib; importlib.invalidate_caches()"); // files written just now must all be importable
  await pyodide.runPythonAsync(code);

  herdMountWeek(pyodide);
  herdMountMore(pyodide); // after the game, so the page is ready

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
