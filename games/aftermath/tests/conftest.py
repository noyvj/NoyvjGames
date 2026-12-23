import importlib.util
import sys
import types
from pathlib import Path

import pytest

from .fakes import FakeDocument, FakeElement, FakeLocalStorage, FakeTimers, create_proxy

GAME_DIR = Path(__file__).resolve().parent.parent
GAME_PY = GAME_DIR / "game.py"

# game.py is split into aftermath_*.py modules in the same folder (see "File map" in CLAUDE.md), so the game
# folder has to be importable, the same way the Pyodide boot script in boot.js writes them next to game.py.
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

SKILL_IDS = [
    "reinforced_infrastructure",
    "community_reserves",
    "early_warning",
    "adaptive_growth",
    "mutual_aid_network",
    "civic_preparedness",
    "climate_hardening",
]

ELEMENT_IDS = [
    "legacy-display",
    "progress-display",
    "next-event-display",
    "last-event-display",
    "mitigation-bar",
    "resources-display",
    "resilience-display",
    "growth-display",
    "run-summary-display",
    "knowledge-points-display",
    "resilience-invest-button",
    "growth-invest-button",
    "resolve-event-button",
    "new-run-button",
    "progress-comparison-display",
    "info-page-toggle-button",
    "info-page-panel",
    "info-page-framing",
    "info-page-tie-in",
    "info-page-sources",
    "achievements-toggle-button",
    "achievements-panel",
    "achievement-toast",
    "achievement-toast-text",
    # K16: "What's New" changelog panel.
    "changelog-toggle-button",
    "changelog-panel",
    # E4: expanded legacy system.
    "legacy-history-panel",
    # E7: reviewing a specific past run's event-by-event breakdown.
    "past-runs-toggle-button",
    "past-runs-panel",
    # E-21 / E-22 / E-20: the Past Runs list container and controls.
    "improvement-streak-display",  # GE-22
    "past-runs-list",
    "past-runs-controls",
    "past-runs-compare",
    "past-runs-status",
    "past-runs-sort",
    "past-runs-filter",
    "past-runs-archived",
    # E8/E16: expected-damage-this-event preview, with numeric severity.
    "expected-damage-display",
    # E9: "X/Y skills unlocked" progress summary.
    "skills-unlocked-display",
    # E11: a proper end-of-run summary panel (beyond the one-line
    # run-summary-display, kept as-is for the tests already pinned to it).
    "run-summary-panel",
    # E12: export/import code for the localStorage-based skill
    # tree/run/legacy history.
    "progress-export-button",
    "progress-export-output",
    "progress-import-input",
    "progress-import-button",
    "progress-code-status",
    # E13: reset skill tree, with an in-UI two-click confirmation.
    "reset-skill-tree-button",
    "skill-tree",
    "status",
    # E14: a dedicated toast for a skill's real-world grounding text,
    # separate from the achievement-unlock toast above.
    "skill-unlock-toast",
    "skill-unlock-toast-text",
    # E17: "toughest run yet" comparison.
    "toughest-run-display",
    # E18: optional extended-run mode toggle.
    "scenario-select",
    "scenario-wrapper",
    "scenario-blurb",
    "real-world-note",
    "real-world-text",
    "real-world-source",
    "societal-memory-display",
    "curriculum-display",
    "mentor-toggle",
    "ghost-note",
    "ghost-toggle",
    "ghost-toggle-wrap",
    "mentor-hint",
    "extended-run-toggle",
    "extended-run-toggle-wrapper",
    # E20: live knowledge-points-if-the-run-ended-now preview.
    "knowledge-preview-display",
    # Backlog wave 2 (E4/E5/E6/E8/E12/E25/E28/E30b).
    "runs-completed-display",
    "generational-memory-display",
    "callout-display",
    "extended-run-toggle-label",
    "settlement-name-input",
    "pinned-skills-display",
    "settlement-badge-toughest",
    # V-CD-6: legacy weathering scars, one per event category.
    "settlement-legacy-scar-weather",
    "settlement-legacy-scar-non-weather",
    "settlement-legacy-scar-social",
    "settlement-legacy-scar-health",
    # E-17: schedule strip.
    "schedule-strip",
    "schedule-detail",
    # E-18: damage waterfall.
    "damage-waterfall",
    "damage-waterfall-body",
    # Round-3 batch: steps, undo, codex, stats, popup, copy, hints.
    "step-x1-button",
    "step-x5-button",
    "step-max-button",
    "undo-allocation-button",
    "codex-toggle-button",
    "codex-panel",
    "stats-toggle-button",
    "stats-panel",
    "damage-prevented-popup",
    "damage-streak-display",
    "event-announcer",
    "flawless-hint-display",
    "run-summary-actions",
    "copy-run-summary-button",
    "copy-run-summary-status",
    "copy-run-summary-area",
    # Batch 2 (2026-10-10): E-19 tree filters, E-25 presets, E-30 save health, E-3 route planner,
    # E-5 plain-text schedule, E-4 run codes and challenges, E-13 schedule builder.
    "skill-search-input",
    "skill-filter-chips",
    "skill-filter-clear",
    "skill-filter-summary",
    "preset-apply-row",
    "preset-select",
    "preset-apply-button",
    "preset-name-input",
    "preset-resilience-input",
    "preset-growth-input",
    "preset-from-turn-button",
    "preset-save-button",
    "preset-list",
    "preset-status",
    "save-health",
    "save-health-text",
    "save-health-export-button",
    "save-health-alert",
    "save-health-code",
    "save-health-code-status",
    "route-planner",
    "route-planner-summary",
    "route-list",
    "route-summary",
    "skill-move",
    "skill-move-from",
    "skill-move-to",
    "skill-move-button",
    "skill-move-status",
    "schedule-text",
    "challenge-banner",
    "challenge-leave-button",
    "challenge-stats",
    "challenge-status",
    "run-end-code-wrap",
    "run-end-code-note",
    "builder-library",
    "builder-draft",
    "builder-summary",
    "builder-name-input",
    "builder-save-button",
    "builder-clear-button",
    "builder-saved-list",
    "builder-code",
    "builder-status",
    # E-2 skill map, E-11 skill ranks, GE-16 unlock reveal (2026-10-11).
    "skill-map-panel",
    "skill-map-canvas",
    "skill-map-viewport",
    "skill-map-detail",
    "skill-map-reveal",
    "skill-map-filter-summary",
    "skill-map-filter-clear",
    "skill-map-search-input",
    "skill-map-chips",
    "skill-map-clear-button",
    "skill-map-unlock-button",
    "skill-map-pin-button",
    "skill-map-text",
    "skill-rank-rules",
    "skill-ranks-summary",
    # GE-10: the Second Founding.
    "founding-panel",
    "founding-status",
    "founding-kept-lost",
    "founding-begin-button",
    "founding-skills",
    "founding-message",
    # R-31: mutual aid from neighbouring towns.
    "neighbour-aid-checkbox",
    "neighbour-aid-display",
    # Batch 3 (2026-10-11): GE-20 mood strip.
    "mood-strip",
    "mood-caption",
    # GE-25: settlement looks.
    "settlement-visual",
    "settlement-look-display",
    # GE-14: the large damage number.
    "hit-number",
    # GE-26: the countdown note under the schedule strip.
    "countdown-note",
    # GE-23: the optional run timer.
    "run-timer-display",
    "run-timer-checkbox",
    # E-31: the achievements tree strip.
    "achievement-strip",
    "achievement-strip-summary",
    "achievement-strip-detail",
    # E-26: the resources line in the docked bar.
    "dock-resources",
    # E-7: the Settlement Chronicle.
    "chronicle-toggle-button",
    "chronicle-panel",
    "chronicle-list",
    "chronicle-copy-button",
    "chronicle-copy-status",
    "chronicle-copy-area",
    # GE-24: the Run options panel.
    "run-options-panel",
    "run-options-body",
    # GE-6 / GE-12: the before-the-next-event panel.
    "event-actions",
]
for _skill in SKILL_IDS:
    ELEMENT_IDS += [
        f"skill-{_skill}-status",
        f"skill-{_skill}-unlock-button",
        f"skill-{_skill}-practice",
        f"skill-{_skill}-helps",  # E-29
        # E15: a settlement-art badge per unlocked skill.
        f"settlement-badge-{_skill}",
        # E30a/E30b: pin button + runs-until-affordable estimate.
        f"skill-{_skill}-pin-button",
        f"skill-{_skill}-eta",
        f"skill-{_skill}-row",  # E-19
        f"skill-{_skill}-rank",  # E-11
    ]

INITIALLY_DISABLED_IDS = [
    "resilience-invest-button",
    "growth-invest-button",
] + [f"skill-{s}-unlock-button" for s in SKILL_IDS]


class GameEnv:
    """Bundles a freshly-loaded game module with its fake DOM."""

    def __init__(self, module, elements, local_storage, timers):
        self.module = module
        self.elements = elements
        self.local_storage = local_storage
        self.timers = timers

    @property
    def run(self):
        return self.module.run

    @property
    def skill_tree(self):
        return self.module.skill_tree

    @property
    def run_history(self):
        return self.module.run_history

    def invest_resilience(self):
        self.elements["resilience-invest-button"].dispatch("click", None)

    def invest_growth(self):
        self.elements["growth-invest-button"].dispatch("click", None)

    def resolve_event(self):
        self.elements["resolve-event-button"].dispatch("click", None)

    def unlock_skill(self, skill_id):
        self.elements[f"skill-{skill_id}-unlock-button"].dispatch("click", None)

    def start_new_run(self):
        self.elements["new-run-button"].dispatch("click", None)

    def toggle_info_page(self):
        self.elements["info-page-toggle-button"].dispatch("click", None)

    def toggle_achievements(self):
        self.elements["achievements-toggle-button"].dispatch("click", None)

    def toggle_past_runs(self):
        self.elements["past-runs-toggle-button"].dispatch("click", None)

    def toggle_changelog(self):
        self.elements["changelog-toggle-button"].dispatch("click", None)

    def reset_skill_tree_click(self):
        self.elements["reset-skill-tree-button"].dispatch("click", None)

    def export_progress(self):
        self.elements["progress-export-button"].dispatch("click", None)
        return self.elements["progress-export-output"].value

    def import_progress(self, code):
        self.elements["progress-import-input"].innerText = code
        self.elements["progress-import-input"].value = code
        self.elements["progress-import-button"].dispatch("click", None)


def _install_pyodide_fakes(elements, local_storage, timers):
    fake_js = types.ModuleType("js")
    fake_js.document = FakeDocument(elements)
    fake_js.localStorage = local_storage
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


@pytest.fixture
def game_env():
    """Loads a brand-new game.py module against a fresh fake DOM.

    game.py runs setup() as a module-level side effect on import, so every
    test gets its own module object (and its own RunState) rather than
    sharing state via Python's normal import cache.
    """
    elements = {}
    for id_ in ELEMENT_IDS:
        FakeElement(id_, registry=elements)
    for id_ in INITIALLY_DISABLED_IDS:
        elements[id_].disabled = True
    local_storage = FakeLocalStorage()
    timers = FakeTimers()
    _install_pyodide_fakes(elements, local_storage, timers)

    spec = importlib.util.spec_from_file_location("game", GAME_PY)
    module = importlib.util.module_from_spec(spec)
    sys.modules["game"] = module
    spec.loader.exec_module(module)  # runs setup() at the bottom of game.py

    yield GameEnv(module, elements, local_storage, timers)

    _remove_pyodide_fakes()
    _forget_game_modules()


def _forget_game_modules():
    # game.py is split into aftermath_*.py modules next to it; each binds `document`, `localStorage` and
    # `setTimeout` from the fake `js` at import, so every test needs fresh copies, exactly as it needs a fresh game.py.
    for name, module in list(sys.modules.items()):
        path = getattr(module, "__file__", None)
        if path and Path(path).resolve().parent == GAME_DIR:
            sys.modules.pop(name, None)
