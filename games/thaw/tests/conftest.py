import importlib.util
import sys
import types
from pathlib import Path

import pytest

from .fakes import FakeDocument, FakeElement, FakeTimers, create_proxy

GAME_DIR = Path(__file__).resolve().parent.parent
GAME_PY = GAME_DIR / "game.py"

# game.py is split into thaw_*.py modules in the same folder (see "File map" in CLAUDE.md), so the game
# folder has to be importable, the same way the Pyodide boot script in boot.js writes them next to game.py.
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

CATEGORIES = ["output", "preserve", "monitor"]

PRESET_NAMES = ["growth", "preservation", "balanced"]

ELEMENT_IDS = [
    "easy-preview",
    "game",
    "round-display",
    "funds-display",
    "temperature-display",
    "temperature-bar",
    "temperature-cap-note",
    "rise-rate-display",
    "melt-status-display",
    "milestone-delay-callout",
    "dampening-display",
    "intervention-feedback-display",
    "acceleration-display",
    "acceleration-bar",
    "trajectory-display",
    "graph",
    "advance-round-button",
    "output-forecast",
    "preserve-forecast",
    "monitor-forecast",
    "region-comparison-best-display",
    "best-region-hidden",
    "personal-best-display",
    "achievements-toggle-button",
    "achievements-panel",
    "achievement-toast",
    "achievement-toast-text",
    # K16: "What's New" changelog panel.
    "changelog-toggle-button",
    "changelog-panel",
    # G11: community "average acceleration factor" comparison panel.
    "community-compare-toggle-button",
    "community-compare-panel",
    "climate-scientist-toggle-button",
    "climate-scientist-panel",
    "temperature-trend",
    "preemptive-callout",
    "tipping-streak-display",
    "science-log-count",
    "science-log-unread",
    "science-log-list",
    "d-intro-note",
    "worst-case-toggle-button",
    "worst-case-panel",
    "d-region-card",
    "d-graph",
    "d-temperature-display",
    "d-funds-display",
    "d-melt-status-display",
    "rescue-button",
    "rescue-status",
    "restoration-status",
    "archive-toggle-button",
    "archive-panel",
    "archive-row-a",
    "archive-row-b",
    "archive-row-c",
    "carbon-bank-display",
    "carbon-bank-a-button",
    "carbon-bank-b-button",
    "carbon-bank-c-button",
    "shared-research-progress",
    "shared-research-story",
    "long-game-toggle-button",
    "long-game-display",
    "framing-toggle-button",
    "framing-summary",
    "forecast-input",
    "forecast-lock-button",
    "forecast-status",
    "forecast-record",
    "policy-stance-growth-button",
    "policy-stance-balanced-button",
    "policy-stance-mitigation-button",
    "policy-stance-display",
    # Round-3 batch: GG-5 routing, GG-27 balance, GG-13 medal, GG-20 phew, GG-28 recap,
    # G-4 inspector, G-24 sparkline, G-10 announcer.
    "sr-announcer",
    "share-status", "share-round", "share-make-button", "share-copy-button", "share-code", "share-take-button",
    "share-leave-button", "share-message",
    "rate-inspector-region",
    "rate-inspector-body",
    "phew-callout",
    "ice-age-display",
    "acceleration-sparkline",
    "highlights-list",
    "highlights-copy-button",
    "highlights-status",
    "routing-source",
    "routing-dest",
    "routing-send-button",
    "routing-preview",
    "routing-display",
    "balance-display",
    "balance-callout",
    "region-comparison",
    # Oct 8 batch: GG-2 Hold the Line, G-1/G-2 Field Notes and compare, G-13 units.
    "hold-line-toggle-button",
    "hold-line-display",
    "escalation-callout",
    "hold-line-result",
    "field-notes-count",
    "field-notes-list",
    "field-notes-bests",
    "field-notes-chart",
    "compare-run-a",
    "compare-run-b",
    "compare-chart",
    "compare-readout",
    "temp-unit-select",
    # Oct 11 batch.
    "session-note",
    "headline-ticker",
    "log-filter-all",
    "log-filter-tipping",
    "log-filter-milestone",
    "log-filter-invest",
    "log-filter-pinned",
    "log-search",
    "log-export-button",
    "log-pin-note",
    "log-status",
    "focus-region",
    "focus-title",
    "focus-graph",
    "focus-readouts",
    "focus-invest-output",
    "focus-invest-preserve",
    "focus-invest-monitor",
    "focus-rescue-button",
    "planner-region",
    "planner-output",
    "planner-preserve",
    "planner-monitor",
    "planner-repeat",
    "planner-chart",
    "planner-readout",
    "planner-reset-button",
    "undo-button",
    "undo-display",
    "replay-first",
    "replay-back",
    "replay-forward",
    "replay-last",
    "replay-slider",
    "replay-label",
    "replay-chart",
    "replay-readouts",
    "replay-log",
    "glossary-strip-terms",
    "glossary-list",
    "load-notice",
    "load-notice-text",
    "load-notice-dismiss",
    "board-body",
    "board-caption",
    "board-th-region",
    "board-sort-region",
    "board-th-temp",
    "board-sort-temp",
    "board-th-accel",
    "board-sort-accel",
    "board-th-damp",
    "board-sort-damp",
    "board-th-funds",
    "board-sort-funds",
    "board-th-since",
    "board-sort-since",
    "board-th-best",
    "board-sort-best",
    # Oct 11 batch 2: G-20, G-21, G-23, G-25, G-30, GG-15, GG-19, GG-23.
    "confirm-threshold-select",
    "confirm-threshold-note",
    "hard-mode-toggle-button",
    "hard-mode-display",
    "settings-code-copy-button",
    "settings-code-restore-button",
    "settings-code-input",
    "settings-code-status",
    "settings-reset-button",
    "pace-display",
    "ghost-sentence",
    "mascots",
    "history-readout",
    "skin-select",
    "skin-note",
    "crate-display",
    "crate-open-button",
    "crate-visual",
    "run-setup-body",
    "station-desk",
    "station-crew",
]
for _category in CATEGORIES:
    ELEMENT_IDS += [f"{_category}-name", f"{_category}-count", f"{_category}-invest-button"]

for _prefix in ("b", "c"):
    ELEMENT_IDS += [
        f"{_prefix}-region-card",
        f"{_prefix}-restoration-status",
        f"{_prefix}-rescue-button",
        f"{_prefix}-rescue-status",
        f"{_prefix}-graph",
        f"{_prefix}-temperature-display",
        f"{_prefix}-temperature-trend",
        f"{_prefix}-funds-display",
        f"{_prefix}-melt-status-display",
        f"{_prefix}-dampening-display",
        f"{_prefix}-acceleration-display",
        f"{_prefix}-trajectory-display",
        f"{_prefix}-strategy-label-input",
    ]
    for _category in CATEGORIES:
        ELEMENT_IDS += [f"{_prefix}-{_category}-count", f"{_prefix}-{_category}-invest-button"]
    for _preset in PRESET_NAMES + ["custom", "save"]:
        ELEMENT_IDS += [f"{_prefix}-preset-{_preset}-button"]

ELEMENT_IDS += [
    "info-page-toggle-button",
    "info-page-panel",
    "info-page-framing",
    "info-page-tie-in",
    "info-page-sources",
]

INITIALLY_DISABLED_IDS = [f"{c}-invest-button" for c in CATEGORIES] + [
    f"{p}-{c}-invest-button" for p in ("b", "c") for c in CATEGORIES
]


class GameEnv:
    """Bundles a freshly-loaded game module with its fake DOM."""

    def __init__(self, module, elements, timers):
        self.module = module
        self.elements = elements
        self.timers = timers

    @property
    def region(self):
        return self.module.region

    def invest(self, category):
        self.elements[f"{category}-invest-button"].dispatch("click", None)

    def invest_secondary(self, prefix, category):
        self.elements[f"{prefix}-{category}-invest-button"].dispatch("click", None)

    def advance_round(self):
        self.elements["advance-round-button"].dispatch("click", None)

    def toggle_info_page(self):
        self.elements["info-page-toggle-button"].dispatch("click", None)

    def toggle_achievements(self):
        self.elements["achievements-toggle-button"].dispatch("click", None)

    def toggle_worst_case_region(self):
        self.elements["worst-case-toggle-button"].dispatch("click", None)

    def toggle_changelog(self):
        self.elements["changelog-toggle-button"].dispatch("click", None)

    def toggle_community_compare(self):
        self.elements["community-compare-toggle-button"].dispatch("click", None)

    def apply_preset(self, prefix, preset_name):
        self.elements[f"{prefix}-preset-{preset_name}-button"].dispatch("click", None)

    def set_strategy_label(self, prefix, value):
        element = self.elements[f"{prefix}-strategy-label-input"]
        element.value = value
        element.dispatch("input", None)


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
    # game.py is split into thaw_*.py modules next to it; each binds `document` and `setTimeout` from the
    # fake `js` at import, so every test needs fresh copies, exactly as it needs a fresh game.py.
    for name, module in list(sys.modules.items()):
        path = getattr(module, "__file__", None)
        if path and Path(path).resolve().parent == GAME_DIR:
            sys.modules.pop(name, None)


@pytest.fixture
def game_env():
    """Loads a brand-new game.py module against a fresh fake DOM.

    game.py runs setup() as a module-level side effect on import, so every
    test gets its own module object (and its own RegionState) rather than
    sharing state via Python's normal import cache.
    """
    elements = {}
    for id_ in ELEMENT_IDS:
        FakeElement(id_, registry=elements)
    for id_ in INITIALLY_DISABLED_IDS:
        elements[id_].disabled = True
    timers = FakeTimers()
    _install_pyodide_fakes(elements, timers)

    spec = importlib.util.spec_from_file_location("game", GAME_PY)
    module = importlib.util.module_from_spec(spec)
    sys.modules["game"] = module
    spec.loader.exec_module(module)  # runs setup() at the bottom of game.py

    yield GameEnv(module, elements, timers)

    _remove_pyodide_fakes()
