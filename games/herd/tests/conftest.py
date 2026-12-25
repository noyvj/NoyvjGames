import importlib.util
import sys
import types
from pathlib import Path

import pytest

from .fakes import FakeDocument, FakeElement, FakeLocalStorage, FakeTimers, create_proxy

GAME_DIR = Path(__file__).resolve().parent.parent
GAME_PY = GAME_DIR / "game.py"

# game.py is split into herd_*.py modules in the same folder (see "File map" in CLAUDE.md), so the game
# folder has to be importable, the same way the Pyodide boot script (boot.js) writes them next to game.py.
if str(GAME_DIR) not in sys.path:
    sys.path.insert(0, str(GAME_DIR))

# browser_helpers.py (the browser-test setup) sits in this folder, so a test can write
# `from browser_helpers import open_game`; the `base` fixture is registered below for every test.
TESTS_DIR = Path(__file__).resolve().parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))
from browser_helpers import base  # noqa: E402,F401  (pytest fixture: the local server for browser tests)

# game.py imports the shared info-page widget (shared/info_page.py) the
# same way the real Pyodide boot script does -- see any game's index.html
# -- so the repo-root shared/ directory has to be importable before
# game.py can be exec'd.
SHARED_DIR = Path(__file__).resolve().parent.parent.parent.parent / "shared"
if str(SHARED_DIR) not in sys.path:
    sys.path.insert(0, str(SHARED_DIR))

MEASURE_IDS = ["feed", "caps", "capture"]

ELEMENT_IDS = [
    # GF-6 Ranch of the Week.
    "week-box",
    "week-status",
    "round-display",
    "funds-display",
    "herd-display",
    "methane-display",
    "coupling-display",
    "pressure-display",
    "methane-bar",
    "score-display",
    "decoupling-summary-display",
    "coupling-gauge",
    "coupling-gauge-label",
    "haze-overlay",
    "grow-herd-button",
    "advance-round-button",
    "farm-event-card",
    "event-text",
    "event-choice-a",
    "event-choice-b",
    "plant-pivot-display",
    "plant-pivot-count",
    "plant-pivot-invest-button",
    "info-page-toggle-button",
    "info-page-panel",
    "info-page-framing",
    "info-page-tie-in",
    "info-page-sources",
    "achievements-toggle-button",
    "achievements-panel",
    "achievement-toast",
    "achievement-toast-text",
    "milestone-toast",
    "milestone-toast-text",
    "report-card-toggle-button",
    "report-card-panel",
    # K16: "What's New" changelog panel.
    "changelog-toggle-button",
    "changelog-panel",
    "grow-consequence-preview",
    "combined-decoupling-display",
    "gauge-range-display",
    "real-world-comparison-display",
    "real-world-comparison-chart",
    "methane-trend-graph",
    "counterfactual-comparison-display",
    "baseline-herd-display",
    "baseline-funds-display",
    "baseline-methane-display",
    "baseline-score-display",
    "pasture-cow-a",
    "pasture-cow-b",
    "pasture-cow-c",
    "pasture-cow-d",
    "pasture-cow-e",
    "pasture-herd-count",
    "pasture-wisp-a",
    "pasture-wisp-c",
    "certification-display",
    # F8: per-browser record-decoupling-ratio marker/label.
    "coupling-gauge-record-display",
    # Round-3 extras (F23/F5/F13/F9/F3/F15/F17/F19/F27/F29).
    "vignette-display", "season-display", "welfare-display", "biogas-display",
    "genetics-display", "genetics-invest-button", "supply-chain-display",
    "supply-chain-invest-button", "variation-checkbox", "cap-checkbox", "cap-display",
    "policy-panel", "policy-display", "policy-subsidy-button", "policy-cash-button",
    "poultry-panel", "poultry-display", "poultry-grow-button", "tagline-display",
    "satellite-panel", "satellite-display", "satellite-open-button",
    "satellite-grow-button", "satellite-retrofit-button",
    "succession-panel", "succession-display", "succession-button",
    "succession-goals", "legacy-tree", "policy-second-opinion-button", "perk-capture-start-button", "perk-heritage-line-button",
    "perk-second-opinion-button", "perk-heritage-farmhouse-button", "perk-family-savings-button", "perk-heritage-flock-button", "perk-mentor-methods-button",
    "litter-count", "litter-invest-button", "biofilter-count", "biofilter-invest-button",
    # Round-3 Herd batch: ratings, streak, collection, lever history, efficiency, cap headroom.
    "rating-display", "streak-display", "collection-summary", "breed-shelf-grid",
    "combo-book-list", "lever-history-list", "lever-history-filter", "round-announcer",
    "advisor-bubble", "rival-strip", "rivals-box", "mix-box", "modes-panel", "daily-box", "crate-box", "ladder-box", "market-box", "disaster-box", "map-box", "snapshot-box", "challenge-line",
    "snapshot-code-box", "snapshot-make-button", "snapshot-load-button", "snapshot-status",
    "round-replay-slider", "round-replay-readout", "round-replay-gauge", "round-replay-markers",
    "cap-headroom-meter", "cap-headroom-display", "cap-headroom-bar",
    "feed-efficiency", "caps-efficiency", "capture-efficiency", "pivot-efficiency",
    "litter-efficiency", "biofilter-efficiency",
    # Round-4 batch: bulk stepper, delta chips, undo, season calendar, breeding rings,
    # poultry comparison, hall of fame, pace note.
    "bulk-stepper", "bulk-1-button", "bulk-5-button", "bulk-max-button", "bulk-note",
    "round-delta-strip", "delta-chip-funds", "delta-chip-methane", "delta-chip-welfare",
    "delta-chip-pressure", "undo-panel", "undo-round-button", "undo-note", "season-calendar",
    "genetics-rings", "poultry-compare", "hall-of-fame", "hall-of-fame-list", "pace-note",
    # Round-5 batch.
    "welfare-bar", "supply-chain-bar",
    "explain-income-button", "explain-methane-button", "explain-coupling-button", "explain-pressure-button",
    "explain-output", "explain-panel",
    "save-recovery-panel", "save-recovery-reasons", "save-recovery-note",
    "save-recovery-defaults-button", "save-recovery-dismiss-button",
    # Round-6 batch: F-1 ranch rules.
    "rule-starting-funds", "rule-starting-funds-value", "rule-season-swing", "rule-season-swing-value",
    "rule-pressure-strength", "rule-pressure-strength-value", "rule-growth-slope", "rule-growth-slope-value",
    "rules-summary", "rules-start-note", "rules-reset-button", "rules-badge",
    # F-9 policy pool.
    "policy-real-display", "policy-history-list",
    # F-7 planner.
    "plan-lever-select", "plan-count-select", "plan-round-select", "plan-add-button", "plan-undo-button",
    "plan-clear-button", "plan-horizon-5-button", "plan-horizon-10-button", "plan-queue-list", "plan-summary",
    "plan-chart", "plan-table", "planner-panel",
    # F-2 ledger.
    "ledger-panel", "ledger-add-button", "ledger-filter", "ledger-clear-button", "ledger-summary", "ledger-chart",
    "ledger-table",
    # Z-3e: the ghost of your best farm.
    "ghost-note", "ghost-toggle", "ghost-toggle-wrap",
    # F-16 pinned strip.
    "pinned-strip", "pin-picker", "pin-note", "pin-funds", "pin-income", "pin-welfare", "pin-methane-round",
    "pin-methane", "pin-score", "pin-herd", "pin-pressure",
    # GF-25 mixer.
    "mixer-panel", "mixer-status", "mixer-start-button", "mixer-stop-button", "mixer-auto-button",
    "mixer-result-button", "mixer-note", "mixer-stats", "mixer-bar", "mixer-marker",
    # GF-10 story.
    "family-story", "family-story-summary", "family-story-status", "family-story-text", "family-story-choices", "family-story-choice-a",
    "family-story-choice-b", "family-story-choice-c", "family-story-retell-button", "family-story-endings",
    # GF-12 cow reactions.
    "cow-listen-button", "cow-bubble",
    # F-11 profiles.
    "profile-select", "next-lever-hint", "settings-reset-button",
    # GF-24 sandbox.
    "sandbox-panel", "sandbox-note", "sandbox-reset-button", "sandbox-herd", "sandbox-herd-value", "sandbox-methane", "sandbox-methane-value", "sandbox-feed", "sandbox-feed-value", "sandbox-caps", "sandbox-caps-value", "sandbox-capture", "sandbox-capture-value", "sandbox-pivot", "sandbox-pivot-value", "sandbox-poultry", "sandbox-poultry-value",
    # GF-3 audits.
    "audit-panel", "audit-headline", "audit-target-coupling", "audit-target-welfare", "audit-reward", "audit-record",
    # GF-23 loadouts.
    # R4-HEMO-8 herd-size slider.
    "herd-slider-container", "herd-size-slider", "herd-slider-value", "herd-slider-methane", "herd-slider-income", "herd-slider-buy-button",
    "loadout-panel", "loadout-summary", "loadout-select", "loadout-note", "loadout-list", "loadout-status",
    # GF-28 blind run.
    "blind-run-checkbox", "blind-run-note", "blind-run-panel", "blind-reveal-text", "blind-reveal-button",
    # GF-21 golden cow.
    "golden-cow-panel", "golden-cow-summary", "golden-cow-claim-button", "golden-cow-status", "golden-cow-glider",
    # GF-17 barns.
    "pasture-visual", "barn-summary", "barn-status", "barn-panel", "barn-use-red", "barn-note-red", "barn-use-stone", "barn-note-stone", "barn-use-green", "barn-note-green", "barn-use-sunflower", "barn-note-sunflower", "barn-use-moonlit", "barn-note-moonlit", "barn-use-gold", "barn-note-gold", "barn-use-farmhouse", "barn-note-farmhouse",
    # F-25 settings code.
    "settings-code-box", "settings-export-button", "settings-import-button", "settings-code-status",
]
for _measure in MEASURE_IDS:
    ELEMENT_IDS += [f"{_measure}-name", f"{_measure}-count", f"{_measure}-invest-button"]

INITIALLY_DISABLED_IDS = (
    ["grow-herd-button", "plant-pivot-invest-button"] + [f"{m}-invest-button" for m in MEASURE_IDS]
)


class GameEnv:
    """Bundles a freshly-loaded game module with its fake DOM."""

    def __init__(self, module, elements, timers, local_storage):
        self.module = module
        self.elements = elements
        self.timers = timers
        self.local_storage = local_storage

    @property
    def farm(self):
        return self.module.farm

    def grow_herd(self):
        self.elements["grow-herd-button"].dispatch("click", None)

    def advance_round(self):
        self.elements["advance-round-button"].dispatch("click", None)

    def toggle_info_page(self):
        self.elements["info-page-toggle-button"].dispatch("click", None)

    def invest_decoupling(self, measure):
        self.elements[f"{measure}-invest-button"].dispatch("click", None)

    def invest_plant_pivot(self):
        self.elements["plant-pivot-invest-button"].dispatch("click", None)

    def toggle_achievements(self):
        self.elements["achievements-toggle-button"].dispatch("click", None)

    def toggle_report_card(self):
        self.elements["report-card-toggle-button"].dispatch("click", None)

    def set_bulk(self, mode):
        self.elements[{1: "bulk-1-button", 5: "bulk-5-button", "max": "bulk-max-button"}[mode]].dispatch("click", None)

    def toggle_changelog(self):
        self.elements["changelog-toggle-button"].dispatch("click", None)

    def reload(self):
        """Re-execs a brand-new game.py module against the *same*
        FakeLocalStorage instance -- simulates a fresh page load on a
        browser that already has a record stored, which is what F8's
        "record persists across a fresh module load" test needs. Reuses
        this env's existing fake DOM elements/timers (a real page reload
        would build fresh DOM nodes too, but nothing under test here reads
        stale state off them -- setup() at the bottom of game.py
        overwrites everything on exec)."""
        for name in ("game", "info_page"):
            sys.modules.pop(name, None)
        _forget_game_modules()
        module = _load_module(self.elements, self.timers, self.local_storage)
        self.module = module
        return module


def _install_pyodide_fakes(elements, timers, local_storage):
    fake_js = types.ModuleType("js")
    fake_js.document = FakeDocument(elements)
    fake_js.setTimeout = timers.setTimeout
    fake_js.localStorage = local_storage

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
    # game.py is split into herd_*.py modules next to it; each binds `document` and `setTimeout` from the
    # fake `js` at import, so every test needs fresh copies, exactly as it needs a fresh game.py.
    for name, module in list(sys.modules.items()):
        path = getattr(module, "__file__", None)
        if path and Path(path).resolve().parent == GAME_DIR:
            sys.modules.pop(name, None)


def _load_module(elements, timers, local_storage):
    """Execs a fresh game.py module against the given fake DOM/storage.
    Factored out of the game_env fixture so GameEnv.reload() (F8's "fresh
    module load against the same localStorage" test) can reuse it."""
    _forget_game_modules()
    _install_pyodide_fakes(elements, timers, local_storage)
    spec = importlib.util.spec_from_file_location("game", GAME_PY)
    module = importlib.util.module_from_spec(spec)
    sys.modules["game"] = module
    spec.loader.exec_module(module)  # runs setup() at the bottom of game.py
    return module


@pytest.fixture
def game_env():
    """Loads a brand-new game.py module against a fresh fake DOM.

    game.py runs setup() as a module-level side effect on import, so every
    test gets its own module object (and its own FarmState) rather than
    sharing state via Python's normal import cache.
    """
    elements = {}
    for id_ in ELEMENT_IDS:
        FakeElement(id_, registry=elements)
    for id_ in INITIALLY_DISABLED_IDS:
        elements[id_].disabled = True
    timers = FakeTimers()
    local_storage = FakeLocalStorage()
    module = _load_module(elements, timers, local_storage)

    yield GameEnv(module, elements, timers, local_storage)

    _remove_pyodide_fakes()
