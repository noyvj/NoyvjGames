import importlib.util
import sys
import types
from pathlib import Path

import pytest

from .fakes import FakeDocument, FakeElement, FakeTimers, create_proxy

GAME_DIR = Path(__file__).resolve().parent.parent
GAME_PY = GAME_DIR / "game.py"

# game.py is split into drift_*.py modules in the same folder (see "File map" in CLAUDE.md), so the game
# folder has to be importable, the same way the Pyodide boot script in boot.js writes them next to game.py.
if str(GAME_DIR) not in sys.path:
    sys.path.insert(0, str(GAME_DIR))

# tests/browser_helpers.py (the shared browser-test set-up) is imported by plain name: `from browser_helpers import open_game`;
# the `base` fixture is registered below for every test.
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

ELEMENT_IDS = [
    "easy-tip",
    "sr-announcer",
    "round-display",
    "season-display",
    "extras-body",
    "decision-card",
    "advisors-body",
    "legacy-body",
    "legacy-capacity",
    "atlas-status",
    "shape-picker",
    "voices-box",
    "voices-body",
    "partners-body",
    "coda-groups",
    "opportunity-line",
    "goals-body",
    "charter-line",
    "homes-box",
    "mix-box",
    "charter-summary",
    "charter-body",
    "night-watch",
    "sister-map",
    "sister-status",
    "sister-code-input",
    "sister-link-button",
    "sister-unlink-button",
    "sister-own-code",
    "night-watch-body",
    "night-watch-button",
    "report-groups",
    "region-week-button",
    "scenario-toggle-button",
    "slot-bar",
    "district-toggle-button",
    "district-panel",
    "district-body",
    "scrubber-toggle-button",
    "scrubber-panel",
    "scrubber-note",
    "scrubber-round-select",
    "scrubber-decision-select",
    "scrubber-swap-select",
    "scrubber-run-button",
    "scrubber-clear-button",
    "scrubber-result",
    "atlas-open-button",
    "trend-layer-rivals-button",
    "rivals-card",
    "dual-toggle-button",
    "dual-panel",
    "dual-body",
    "funds-display",
    "total-capacity-display",
    "personal-best-display",
    "net-positive-badge",
    "arrival-dot-1",
    "arrival-dot-2",
    "arrival-dot-3",
    "arrival-dot-4",
    "arrival-dot-5",
    "arrival-dot-6",
    "arrival-dot-7",
    "arrivals-display",
    "total-arrivals-display",
    "strain-display",
    "strain-bar",
    "strain-consequence-display",
    "integrated-display",
    "pending-display",
    "integration-turning-point-display",
    "severity-density-callout",
    "uganda-comparison-display",
    "resettlement-benchmark-display",
    "service-quality-display",
    "service-quality-bar",
    "economic-health-display",
    "economic-health-bar",
    "economic-health-reference-display",
    "social-cohesion-display",
    "social-cohesion-bar",
    "wellbeing-display",
    "wellbeing-message-display",
    "thriving-callout-display",
    "checkpoint-display",
    "session-milestone-display",
    "control-region-contrast-display",
    "trend-graph",
    "trend-graph-message",
    "region-visual-building-a",
    "region-visual-building-b",
    "region-visual-building-c",
    "region-visual-building-d",
    "region-visual-building-e",
    "region-visual-building-f",
    "housing-name",
    "housing-count",
    "housing-invest-button",
    "learning-display",
    "second-wave-display",
    # W2-drift: sourced real-world note
    "real-world-note",
    "real-world-text",
    "real-world-source",
    "neighbor-panel",
    "neighbor-display",
    "neighbor-open-button",
    "neighbor-housing-button",
    "neighbor-services-button",
    "neighbor-infrastructure-button",
    "neighbor-support-button",
    "policy-credentialing-name",
    "policy-credentialing-button",
    "policy-language-access-name",
    "policy-language-access-button",
    "policy-sponsorship-name",
    "policy-sponsorship-button",
    "housing-effect-display",
    "services-name",
    "services-count",
    "services-invest-button",
    "services-effect-display",
    "infrastructure-name",
    "infrastructure-count",
    "infrastructure-invest-button",
    "infrastructure-effect-display",
    "advance-round-button",
    "coda-button",
    "coda-section",
    "coda-message-display",
    "coda-service-quality-bar",
    "coda-service-quality-before-marker",
    "coda-service-quality-values",
    "coda-economic-health-bar",
    "coda-economic-health-before-marker",
    "coda-economic-health-values",
    "coda-social-cohesion-bar",
    "coda-social-cohesion-before-marker",
    "coda-social-cohesion-values",
    "coda-wellbeing-display",
    "info-page-toggle-button",
    "info-page-panel",
    "info-page-framing",
    "info-page-tie-in",
    "info-page-sources",
    "achievements-toggle-button",
    "accelerated-severity-toggle-button",
    "achievements-panel",
    "achievement-toast",
    "achievement-toast-text",
    "changelog-toggle-button",
    "changelog-panel",
    "recovery-badge",
    "capacity-milestone-display",
    "region-name-input",
    "forecast-display",
    "service-quality-trend",
    "service-quality-target",
    "economic-health-trend",
    "economic-health-target",
    "social-cohesion-trend",
    "social-cohesion-target",
    "thriving-vignette-box",
    "thriving-vignette-display",
    "non-visual-toggle-button",
    "non-visual-tables",
    "nv-status-body",
    "nv-arrival-body",
    "nv-gauges-body",
    "non-visual-summary",
    "crisis-start-toggle-button",
    "realloc-button",
    "realloc-note",
    "realloc-from",
    "realloc-to",
    "roi-display",
    "coda-control-display",
    "coda-legacy-display",
    "coda-legacy-community-button",
    "coda-legacy-services-button",
    "coda-legacy-economy-button",
    # Round-3 batch (Oct 2026): ledger, undo family, play rounds, collection.
    "ledger-toggle-button",
    "ledger-panel",
    "ledger-summary",
    "ledger-table",
    "ledger-sort-select",
    "ledger-filter-select",
    "copy-ledger-csv-button",
    "ledger-copy-status",
    "ledger-copy-area",
    "reset-round-button",
    "rewind-button",
    "play-rounds-button",
    "round-tools-note",
    "round-recap-details",
    "round-recap-display",
    "collection-toggle-button",
    "collection-panel",
    "collection-list",
    "collection-summary-display",
    "region-title-display",
    # Round-3 batch 2 (Oct 8): Perfect Fit, Crisis Calendar, Council, Autopilot, stars, summary.
    "perfect-fit-display",
    "calendar-toggle-button",
    "calendar-display",
    "calendar-brace-button",
    "calendar-note",
    "council-status",
    "council-pick-education",
    "council-pick-housing",
    "council-pick-transit",
    "council-tree",
    "autopilot-share-select",
    "autopilot-surplus-select",
    "autopilot-reserve-select",
    "autopilot-rounds-select",
    "autopilot-run-button",
    "autopilot-note",
    "autopilot-log",
    "run-stars-display",
    "copy-summary-button",
    "summary-copy-area",
    # Round-4 batch (Oct 11): pending pipeline, sparklines, HUD sources.
    "pending-pipeline",
    "pending-pipeline-text",
    "pending-band-new",
    "pending-band-recent",
    "pending-band-old",
    "service-quality-spark",
    "economic-health-spark",
    "social-cohesion-spark",
    "trend-legend",
    "trend-range-10-button",
    "trend-range-25-button",
    "trend-range-all-button",
    "trend-layer-strain-button",
    "trend-layer-wellbeing-button",
    "trend-layer-control-button",
    "trend-layer-roi-button",
    "trend-layer-events-button",
    "template-1-name",
    "template-1-save",
    "template-1-apply",
    "template-1-summary",
    "template-2-name",
    "template-2-save",
    "template-2-apply",
    "template-2-summary",
    "template-3-name",
    "template-3-save",
    "template-3-apply",
    "template-3-summary",
    "template-note",
    "load-note-box",
    "load-note",
    "load-note-dismiss",
    "news-ticker",
    "region-visual",
    "skin-dusk-button",
    "skin-seaside-button",
    "skin-alpine-button",
    "skin-desert-button",
    "skin-neon-button",
    "skin-note",
    "hud-round-display",
    "hud-strain-display",
    "hud-wellbeing-display",
    # Oct 11 batch 3: tiers, assist, confirm, save nudge, glossary, report, confetti.
    "tier-details",
    "tier-summary",
    "tier-line",
    "tier-gentle-button",
    "tier-standard-button",
    "tier-rigorous-button",
    "tier-demanding-button",
    "tier-note",
    "tier-best-table",
    "tier-best-note",
    "assist-off-button",
    "assist-suggest-button",
    "assist-explain-button",
    "assist-note",
    "assist-suggestion",
    "assist-reasons",
    "confirm-threshold-select",
    "confirm-threshold-note",
    "settings-reset-button",
    "save-nudge-box",
    "save-nudge",
    "save-nudge-dismiss",
    "glossary-capacity-button",
    "glossary-strain-button",
    "glossary-integration-button",
    "glossary-control-button",
    "glossary-pop",
    "glossary-pop-text",
    "glossary-more-button",
    "report-toggle-button",
    "report-panel",
    "report-card",
    "report-copy-button",
    "report-print-button",
    "report-copy-status",
    "report-copy-area",
    "report-print-sheet",
    "band-confetti",
    "band-change-note",
    # Z-3e4: the ghost of your best region.
    "ghost-note",
    "ghost-toggle",
    "ghost-toggle-wrap",
]


class GameEnv:
    """Bundles a freshly-loaded game module with its fake DOM."""

    def __init__(self, module, elements, timers=None):
        self.module = module
        self.elements = elements
        self.timers = timers

    @property
    def region(self):
        return self.module.region

    def advance_round(self):
        self.elements["advance-round-button"].dispatch("click", None)

    def toggle_coda(self):
        self.elements["coda-button"].dispatch("click", None)

    def toggle_info_page(self):
        self.elements["info-page-toggle-button"].dispatch("click", None)

    def toggle_achievements(self):
        self.elements["achievements-toggle-button"].dispatch("click", None)

    def toggle_changelog(self):
        self.elements["changelog-toggle-button"].dispatch("click", None)

    def invest(self, capacity_type):
        self.elements[f"{capacity_type}-invest-button"].dispatch("click", None)

    def set_strain_log(self, values):
        """Z25: test helper for stubbing strain_log directly (bypassing
        advance_round()) to control average_strain()/service_quality()
        at a fixed value, while keeping the running _strain_sum/
        _strain_count/_ever_critical_strain fields consistent with it --
        the same recompute-from-strain_log fallback load_state() uses
        for an old save that predates those fields. Without this,
        average_strain() (which now reads _strain_sum/_strain_count, not
        strain_log itself) would silently ignore a directly-assigned
        strain_log."""
        region = self.region
        region.strain_log = list(values)
        region._strain_sum = sum(region.strain_log)
        region._strain_count = len(region.strain_log)
        critical_threshold = self.module.STRAIN_LEVEL_THRESHOLDS[2][0]
        region._ever_critical_strain = any(s >= critical_threshold for s in region.strain_log)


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


@pytest.fixture
def game_env():
    """Loads a brand-new game.py module against a fresh fake DOM.

    game.py runs setup() as a module-level side effect on import, so every
    test gets its own module object (and its own RegionState) rather than
    sharing state via Python's normal import cache.
    """
    elements = {id_: FakeElement(id_) for id_ in ELEMENT_IDS}
    timers = FakeTimers()
    _install_pyodide_fakes(elements, timers)

    spec = importlib.util.spec_from_file_location("game", GAME_PY)
    module = importlib.util.module_from_spec(spec)
    sys.modules["game"] = module
    spec.loader.exec_module(module)  # runs setup() at the bottom of game.py

    yield GameEnv(module, elements, timers)

    _remove_pyodide_fakes()
    _forget_game_modules()


def _forget_game_modules():
    # game.py is split into drift_*.py modules next to it; each binds `document` and `setTimeout` from the fake `js`
    # at import, so every test needs fresh copies, exactly as it needs a fresh game.py.
    for name, module in list(sys.modules.items()):
        path = getattr(module, "__file__", None)
        if path and Path(path).resolve().parent == GAME_DIR:
            sys.modules.pop(name, None)
