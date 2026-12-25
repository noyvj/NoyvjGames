import importlib.util
import random
import sys
import types
from pathlib import Path

import pytest

from .fakes import FakeDocument, FakeElement, FakeTimers, create_proxy

GAME_DIR = Path(__file__).resolve().parent.parent
GAME_PY = GAME_DIR / "game.py"

# game.py is split into grid_*.py modules in the same folder (see "File map" in CLAUDE.md), so the game
# folder has to be importable, the same way the Pyodide boot script (boot.js) writes them next to game.py.
if str(GAME_DIR) not in sys.path:
    sys.path.insert(0, str(GAME_DIR))
# tests/browser_helpers.py (the shared browser-test set-up) is imported by plain name: `from browser_helpers import base, open_game`.
TESTS_DIR = Path(__file__).resolve().parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))
from browser_helpers import base  # noqa: E402,F401  (fixture for the browser tests)

# game.py imports the shared info-page widget (shared/info_page.py) the
# same way the real Pyodide boot script does -- see any game's index.html
# -- so the repo-root shared/ directory has to be importable before
# game.py can be exec'd.
SHARED_DIR = Path(__file__).resolve().parent.parent.parent.parent / "shared"
if str(SHARED_DIR) not in sys.path:
    sys.path.insert(0, str(SHARED_DIR))

QUIET_SEED = "GRID-BCDFG"
PLANT_TYPES = ["coal", "gas", "nuclear", "solar", "wind", "hydro", "battery"]
# C2: battery is storage, not generation -- it has no plant-mix chart row
# (see game.py's GENERATION_TYPES comment).
GENERATION_PLANT_TYPES = [t for t in PLANT_TYPES if t != "battery"]

ELEMENT_IDS = [
    "round-display",
    "demand-display",
    "funds-display",
    "capacity-display",
    "emissions-display",
    "fossil-share-display",
    "event-display",
    "score-display",
    "trend-display",
    "aging-event-display",
    "emissions-bar",
    "disruption-risk-display",
    "score-bar",
    "trend-graph",
    "trend-graph-message",
    "global-comparison-message",
    "real-grid-select",
    "real-grid-verdict",
    "real-grid-table",
    "real-grid-source",
    "capacity-factor-panel",
    "capacity-factor-table",
    "capacity-factor-source",
    "shadow-select",
    "shadow-verdict",
    "shadow-table",
    "renewable-blurb",
    "regional-grid-connect-button",
    "regional-grid-display",
    "advance-round-button",
    "info-page-toggle-button",
    "info-page-panel",
    "info-page-framing",
    "info-page-tie-in",
    "info-page-sources",
    "achievements-toggle-button",
    "achievements-panel",
    # "What's New" changelog panel (site-wide goal, origin K16)
    "changelog-toggle-button",
    "changelog-panel",
    "summary-toggle-button",
    "summary-panel",
    # Round-3 pass (2026-09-20): demand response (C7), weather log (C17),
    # policy lever (C19).
    "weather-log-toggle-button",
    "weather-log-panel",
    "demand-response-button",
    "demand-response-level-display",
    "policy-lever-banner",
    "active-policy-display",
    "policy-accept-carbon-pricing-button",
    "policy-accept-renewable-subsidy-button",
    "policy-decline-button",
    "achievement-toast",
    "achievement-toast-text",
    "retire-callout",
    "retire-callout-dismiss-button",
    "maintain-callout",
    "maintain-callout-dismiss-button",
    "renewable-milestone-callout",
    "renewable-milestone-dismiss-button",
    "disruption-toast",
    "disruption-toast-text",
    "funds-breakdown-revenue",
    "funds-breakdown-build",
    "funds-breakdown-maintenance",
    "funds-breakdown-disruption",
    "steeper-demand-toggle-button",
    "weather-variability-toggle-button",
    "scenario-toggle-button",
    "streak-display",
    "career-toggle-button",
    "career-panel",
    "career-stats-display",
    "career-preview-display",
    "career-finish-button",
    "career-tree-summary",
    "career-tree",
    "career-whatif",
    "career-whatif-verdict",
    "start-option-select",
    "start-option-note",
    "run-seed-display",
    "run-seed-input",
    "run-seed-apply-button",
    "run-seed-copy-button",
    "run-seed-note",
    "ironman-toggle-button",
    "undo-build-button",
    "grant-banner",
    "grant-text",
    "grant-accept-button",
    "grant-decline-button",
    "grant-message-display",
    "peek-forecast-button",
    "peek-forecast-display",
    "perfect-streak-display",
    "eulogy-display",
    "career-records-display",
    "career-record-flash",
    "career-next-perk-display",
    "career-history-chart",
    "career-history-list",
    "career-lifetime-display",
    "career-heatmap",
    "career-data-field",
    "career-export-button",
    "career-import-button",
    "career-reset-button",
    "career-data-status",
    "auto-advance-button",
    "auto-advance-status",
    "round-recap-summary",
    "round-recap-body",
    "difficulty-preset-select",
    "difficulty-header-display",
    "difficulty-preset-note",
    "arbitrage-mode-button",
    "arbitrage-status-display",
    "emergency-status-display",
    "map-body",
    "daily-grid-status",
    "daily-grid-history",
    "funds-bar-revenue",
    "funds-bar-build",
    "funds-bar-maintenance",
    "funds-bar-disruption",
]
for _plant in PLANT_TYPES:
    ELEMENT_IDS += [
        f"{_plant}-count",
        f"{_plant}-build-button",
        f"{_plant}-retire-button",
        f"{_plant}-maintain-button",
        f"{_plant}-maintenance-schedule-select",
        f"{_plant}-name",
        f"{_plant}-wear-pct",
        f"{_plant}-risk-badge",
        f"{_plant}-names",
    ]
for _plant in GENERATION_PLANT_TYPES:
    ELEMENT_IDS += [
        f"{_plant}-mix-bar",
        f"{_plant}-mix-pct",
        f"{_plant}-mix-row",
    ]
for _plant in PLANT_TYPES:
    ELEMENT_IDS.append(f"{_plant}-row")
ELEMENT_IDS.append("mix-hover-readout")
ELEMENT_IDS.append("sr-announcer")
# Display preferences (C-12 trend lines, GC-9 ghost, C-19 table view).
ELEMENT_IDS += [f"trend-show-{k}" for k in ("emissions", "cost", "benchmark", "funds", "demand", "clean", "ghost")]
ELEMENT_IDS += ["chart-table-view", "trend-ghost-note", "mix-table", "gauge-table"]
ELEMENT_IDS += ["pref-coach", "coach-panel", "coach-text", "settings-reset-button", "confirm-reset-button", "confirm-reset-status",
                "pref-number-format", "pref-unit", "funds-delta-display",
                "skyline-strip", "skyline-graphic", "skyline-caption", "pref-skyline", "gridley-line", "pref-gridley",
                "needle-gauge", "needle-gauge-needle", "needle-gauge-caption", "needle-gauge-graphic", "pref-gauge-effects",
                "pref-chart-theme", "pref-unlock-flash", "round-animation", "pref-round-animation", "plant-keys-hint", "slots-panel", "slot-select", "slot-name-input", "slot-save-button", "slot-load-button", "slot-new-button",
                "slot-clear-button", "slot-status", "schematic-panel", "schematic-graphic", "schematic-caption", "schematic-save-button", "schematic-save-status",
                "sandbox-balance", "sandbox-bal-reset", "sandbox-bal-note",
                "sandbox-bal-cost-decay", "sandbox-bal-cost-decay-out", "sandbox-bal-breakdown", "sandbox-bal-breakdown-out",
                "sandbox-bal-growth", "sandbox-bal-growth-out", "sandbox-bal-revenue", "sandbox-bal-revenue-out", "trend-controls", "plant-mix",
                "rank-display", "career-rank-display", "rank-theme-select", "rank-theme-note"]
# Plan table.
ELEMENT_IDS += ["plan-table", "plan-body"] + [f"plan-sort-{k}" for k in ("plant", "cost", "output", "emissions", "payback")]

# C-14 fleet overview.
ELEMENT_IDS += ["fleet-body"] + [f"fleet-sort-{k}" for k in ("plant", "count", "wear", "risk", "next", "revenue")]

ELEMENT_IDS += ["electrification-display", "grid-view-data"]
ELEMENT_IDS += ["bench-panel", "bench-voltage", "bench-current", "bench-distance", "bench-readout"]
ELEMENT_IDS += ["autoplan-panel", "autoplan-text", "autoplan-build-button"]
ELEMENT_IDS += ["scrub-panel", "scrub-slider", "scrub-readout"]
ELEMENT_IDS += ["boss-toggle-button", "boss-display"]
ELEMENT_IDS += ["ribbon-note", "pref-ribbon-juice"]
ELEMENT_IDS += ["challenge-panel", "challenge-summary", "challenge-cycle-button", "challenge-text", "challenge-bests"]
ELEMENT_IDS += ["town-panel", "town-summary", "town-text", "town-meter", "town-retrain-button", "town-phased-button"]
ELEMENT_IDS += ["storm-panel", "storm-summary", "storm-text", "storm-toggle-button", "storm-insulate-button"]
ELEMENT_IDS += ["rnd-panel", "rnd-summary", "rnd-text", "rnd-solar-button", "rnd-wind-button", "rnd-hydro-button"]
ELEMENT_IDS += ["market-panel", "market-summary", "market-text", "market-toggle-button", "market-contract-button"]
ELEMENT_IDS += ["autopilot-panel", "autopilot-summary", "autopilot-text", "autopilot-run-button"] + [f"autopilot-rule-{i}-{k}" for i in (1, 2, 3) for k in ("plant", "reserve")]
ELEMENT_IDS += ["campaign-panel", "campaign-summary", "campaign-text", "campaign-level-button", "campaign-leave-button", "campaign-share-text", "campaign-copy-button"]
ELEMENT_IDS += ['custom-panel', 'custom-summary', 'custom-note', 'custom-weather', 'custom-apply-button', 'custom-name', 'custom-save-button', 'custom-saved', 'custom-delete-button', 'custom-code', 'custom-copy-button', 'custom-load-button', 'custom-funds', 'custom-demand', 'custom-growth', 'custom-coal', 'custom-gas', 'custom-solar', 'custom-wind', 'custom-funds-out', 'custom-demand-out', 'custom-growth-out', 'custom-coal-out', 'custom-gas-out', 'custom-solar-out', 'custom-wind-out']
ELEMENT_IDS += ['replay-panel', 'replay-summary', 'replay-note', 'replay-code', 'replay-make-button', 'replay-copy-button', 'replay-watch-button', 'replay-slider', 'replay-readout', 'replay-result']
ELEMENT_IDS += ["compare-panel", "compare-summary", "compare-body"]
ELEMENT_IDS += ["newplants-panel", "newplants-summary", "newplants-body"]
ELEMENT_IDS += ["neighbours-panel", "neighbours-summary", "neighbours-body", "storm-prep"]
ELEMENT_IDS += ["dispatch-panel", "dispatch-summary", "dispatch-body"]
ELEMENT_IDS += [i for i in ("fleet-overview", "schematic-panel", "plan-table", "capacity-factor-panel") if i not in ELEMENT_IDS]
ELEMENT_IDS += ["game", "deck-notices", "deck-city", "deck-plants", "deck-goals", "deck-play"]
INITIALLY_DISABLED_IDS = (
    [f"{p}-build-button" for p in PLANT_TYPES]
    + [f"{p}-retire-button" for p in PLANT_TYPES]
    + [f"{p}-maintain-button" for p in PLANT_TYPES]
    + [f"{p}-maintenance-schedule-select" for p in PLANT_TYPES]
)


class GameEnv:
    """Bundles a freshly-loaded game module with its fake DOM."""

    def __init__(self, module, elements, timers):
        self.module = module
        self.elements = elements
        self.timers = timers

    @property
    def state(self):
        return self.module.state

    def build(self, plant_type):
        self.elements[f"{plant_type}-build-button"].dispatch("click", None)

    def retire(self, plant_type):
        self.elements[f"{plant_type}-retire-button"].dispatch("click", None)

    def maintain(self, plant_type):
        self.elements[f"{plant_type}-maintain-button"].dispatch("click", None)

    def set_maintenance_schedule(self, plant_type, interval):
        """TODO-C23: mirrors a real <select> 'change' event -- sets the
        element's own `.value` (what a browser does natively before
        dispatching change) then fires a change event whose `.target` is
        the select itself, so game.py's handler can read
        `event.target.value` the same way it would from a real DOM
        event."""
        select = self.elements[f"{plant_type}-maintenance-schedule-select"]
        select.value = str(interval)

        class _FakeChangeEvent:
            pass

        event = _FakeChangeEvent()
        event.target = select
        select.dispatch("change", event)

    def advance_round(self):
        self.elements["advance-round-button"].dispatch("click", None)

    def toggle_info_page(self):
        self.elements["info-page-toggle-button"].dispatch("click", None)

    def toggle_achievements(self):
        self.elements["achievements-toggle-button"].dispatch("click", None)

    def toggle_changelog(self):
        self.elements["changelog-toggle-button"].dispatch("click", None)

    def toggle_summary_panel(self):
        self.elements["summary-toggle-button"].dispatch("click", None)

    def toggle_steeper_demand(self):
        self.elements["steeper-demand-toggle-button"].dispatch("click", None)

    def toggle_weather_variability(self):
        self.elements["weather-variability-toggle-button"].dispatch("click", None)

    def toggle_weather_log(self):
        self.elements["weather-log-toggle-button"].dispatch("click", None)

    def auto_advance(self):
        self.elements["auto-advance-button"].dispatch("click", None)

    def choose_difficulty_preset(self, key):
        select = self.elements["difficulty-preset-select"]
        select.value = key

        class _Event:
            pass

        event = _Event()
        event.target = select
        select.dispatch("change", event)

    def toggle_career(self):
        self.elements["career-toggle-button"].dispatch("click", None)

    def cycle_arbitrage_mode(self):
        self.elements["arbitrage-mode-button"].dispatch("click", None)

    def invest_demand_response(self):
        self.elements["demand-response-button"].dispatch("click", None)

    def enact_carbon_pricing(self):
        self.elements["policy-accept-carbon-pricing-button"].dispatch("click", None)

    def enact_renewable_subsidy(self):
        self.elements["policy-accept-renewable-subsidy-button"].dispatch("click", None)

    def decline_policy(self):
        self.elements["policy-decline-button"].dispatch("click", None)


def _install_pyodide_fakes(elements, timers):
    fake_js = types.ModuleType("js")
    fake_js.document = FakeDocument(elements)
    fake_js.setTimeout = timers.setTimeout

    fake_pyodide = types.ModuleType("pyodide")
    fake_pyodide_ffi = types.ModuleType("pyodide.ffi")
    fake_pyodide_ffi.create_proxy = create_proxy
    fake_pyodide.ffi = fake_pyodide_ffi

    sys.modules["js"] = fake_js
    sys.modules["pyodide"] = fake_pyodide
    sys.modules["pyodide.ffi"] = fake_pyodide_ffi


def _remove_pyodide_fakes():
    # "info_page" is popped too, alongside "game" -- it's a plain `import
    # info_page` (not spec_from_file_location like game.py), so without
    # this it would stay cached in sys.modules across tests with its
    # `from js import document` binding pinned to whichever test's fake
    # document happened to be active on its first import.
    for name in ("js", "pyodide", "pyodide.ffi", "game", "info_page"):
        sys.modules.pop(name, None)
    _forget_game_modules()


def _forget_game_modules():
    # game.py is split into grid_*.py modules next to it; each binds `document` and `setTimeout` from the
    # fake `js` at import, so every test needs fresh copies, exactly as it needs a fresh game.py.
    for name, module in list(sys.modules.items()):
        path = getattr(module, "__file__", None)
        if path and Path(path).resolve().parent == GAME_DIR:
            sys.modules.pop(name, None)


@pytest.fixture
def game_env():
    """Loads a brand-new game.py module against a fresh fake DOM.

    game.py runs setup() as a module-level side effect on import, so every
    test gets its own module object (and its own GridState) rather than
    sharing state via Python's normal import cache.
    """
    # Run seeds are drawn from Python's random (game.new_run_seed), so fix it: every test starts from the
    # same seed and nothing depends on a lucky or unlucky grant offer.
    random.seed(20261008)
    _forget_game_modules()
    elements = {id_: FakeElement(id_) for id_ in ELEMENT_IDS}
    for id_ in INITIALLY_DISABLED_IDS:
        elements[id_].disabled = True
    timers = FakeTimers()
    _install_pyodide_fakes(elements, timers)

    spec = importlib.util.spec_from_file_location("game", GAME_PY)
    module = importlib.util.module_from_spec(spec)
    sys.modules["game"] = module
    spec.loader.exec_module(module)  # runs setup() at the bottom of game.py
    module.load_lazy_parts()  # LZ-4: the panels the page fetches when first opened are all present in tests
    # A seed that offers no surprise grant in its first 40 rounds, so the older tests (which count rounds
    # and funds exactly) never meet one; the grant tests set their own seeds.
    module.state.seed = QUIET_SEED

    yield GameEnv(module, elements, timers)

    _remove_pyodide_fakes()
