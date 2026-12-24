import importlib.util
import sys
import types
from pathlib import Path

import pytest

from .fakes import FakeDocument, FakeElement, FakeTimers, create_proxy

GAME_DIR = Path(__file__).resolve().parent.parent
GAME_PY = GAME_DIR / "game.py"

# game.py is split into loop_*.py modules in the same folder (see "File map" in CLAUDE.md), so the game
# folder has to be importable, the same way the Pyodide boot script in index.html writes them next to game.py.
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
    "easy-tip",  # AN-17
    "chain-flow",
    "stage-extract",
    "stage-discard",
    "chain-flow-message",
    "cycle-display",
    "funds-display",
    "extraction-display",
    "production-display",
    "total-extracted-display",
    "damage-display",
    "damage-ceiling-note",
    "damage-bar",
    "circular-fraction-display",
    "lifetime-circular-display",
    "circular-bar",
    "score-display",
    "trend-display",
    "real-world-comparison-display",
    "return-flow-row",
    "import-flow-row",
    "vignette-display",
    "trade-network-display",
    "trade-link-count",
    "trade-link-invest-button",
    "advance-cycle-button",
    "pool-donate-button",
    "pool-donate-status",
    "pool-display",
    "repair-name",
    "repair-count",
    "repair-invest-button",
    "reuse-name",
    "reuse-count",
    "reuse-invest-button",
    "recycle-name",
    "recycle-count",
    "recycle-invest-button",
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
    "loop-closed-banner",
    "goods-category-picker",
    "scorecard-list",
    "passport-summary",
    "passport-list",
    "culture-name",
    "culture-count",
    "culture-invest-button",
    "culture-stats",
    "redesign-repair-button",
    "redesign-reuse-button",
    "redesign-recycle-button",
    "focus-repair-button",
    "focus-reuse-button",
    "focus-recycle-button",
    "challenge-mode-button",
    "zero-waste-mode-button",
    "mode-status",
    "goods-category-electronics-button",
    "goods-category-clothing-button",
    "goods-category-furniture-button",
    "reset-chain-button",
    "regional-trade-count",
    "regional-trade-invest-button",
    "repair-stats",
    "reuse-stats",
    "recycle-stats",
    "loop-ring-node-repair",
    "loop-ring-node-reuse",
    "loop-ring-node-recycle",
    "score-breakdown-display",
    "loop-projection-display",
    "sector-comparison-display",
    "streak-display",
    # Round-2 additions.
    "loop-closed-banner-text",
    "featured-goods-display",
    "relabel-goods-panel",
    "relabel-electronics-button",
    "relabel-clothing-button",
    "relabel-furniture-button",
    "circular-burst",
    "streak-progress",
    "streak-since-display",
    "score-pie",
    "score-pie-legend",
    "audit-body",
    "reset-chain-message",
    "regional-hint",
    "regional-hint-dismiss-button",
    "overseas-trade-count",
    "overseas-trade-invest-button",
    "network-map-display",
    # H25b/H29b: opt-in rich SVG maps.
    "trade-network",
    "network-map-panel",
    "trade-visual-toggle-button",
    "trade-visual",
    "trade-visual-body",
    "trade-visual-unsupported",
    "supply-visual-toggle-button",
    "supply-visual",
    "supply-visual-body",
    "supply-visual-unsupported",
    # Round 3: secret category, near-miss, combo, insurance, career, accessible summary.
    "goods-category-shipyard-button",
    "secret-category-hint",
    "cost-equation-display",
    "near-miss-display",
    "combo-display",
    "insurance-button",
    "insurance-status",
    "a11y-chain-list",
    "cycle-live-summary",
    "plates-list",
    "plates-count",
    "plate-live",
    "secret-progress",
    "career-records",
    "run-options-body",
    "slot-switcher",
    "franchise-panel",
    "lab-body",
    "lab-summary",
    "puzzle-bar",
    "autopilot-panel",
    "autopilot-body",
    "franchise-summary",
    "franchise-body",
    "cards-panel",
    "cards-summary",
    "cards-list",
    "cards-source",
    "summary-text",
    "copy-summary-button",
    "copy-summary-status",
    # H-14: buy-multiple chips.
    "buy-x1-button",
    "buy-x5-button",
    "buy-x10-button",
    # GH-18: rewind token.
    "rewind-button",
    "rewind-status",
    "rewind-token-display",
    # GH-3: market shocks.
    "market-shocks-button",
    "shock-status",
    "shock-banner",
    # GH-5: Rival Corporation.
    "rival-button",
    "rival-status",
    "rival-lines",
    "rival-race",
    "rival-bar-you",
    "rival-bar-rival",
    # H-10 / H-28 / H-1: ledger, notes, past chains.
    "cycle-note-input",
    "cycle-note-row",
    "ledger-table",
    "ledger-sort-select",
    "ledger-copy-button",
    "ledger-copy-status",
    "past-chains-chart",
    "past-chains-list",
    "past-chains-empty",
    # H-12: Founder rank.
    "rank-badge",
    "rank-detail",
    # GH-13 / GH-16: purchase juice and the strain cracks.
    "invest-ripple",
    "invest-float",
    "game",
    # H-30: replay tips.
    "replay-tips-button",
    "replay-tips-status",
    # GH-23: ring themes.
    "ring-theme-standard",
    "ring-theme-neon",
    "ring-theme-blueprint",
    "ring-theme-paper",
    "ring-theme-status",
    # H-27: load integrity note.
    "load-note",
    "load-note-list",
    "load-note-dismiss",
    # Oct 11 batch: narrator, sparklines, planner, Assist, ghost codes.
    "narrator-line",
    "narrator-history",
    "spark-repair",
    "spark-reuse",
    "spark-recycle",
    "assist-select",
    "assist-status",
    "assist-hint",
    "planner-add-repair-button",
    "planner-add-reuse-button",
    "planner-add-recycle-button",
    "planner-add-trade-button",
    "planner-add-regional-button",
    "planner-add-overseas-button",
    "planner-horizon-select",
    "planner-slot-select",
    "planner-undo-button",
    "planner-clear-button",
    "planner-commit-button",
    "planner-message",
    "planner-table",
    "planner-summary",
    "ghost-code-output",
    "ghost-copy-button",
    "ghost-code-input",
    "ghost-load-button",
    "ghost-clear-button",
    "ghost-message",
    "ghost-compare",
    "ghost-table",
    "ghost-gap",
    "ghost-sparks",
    "ghost-buys",
]


class GameEnv:
    """Bundles a freshly-loaded game module with its fake DOM."""

    def __init__(self, module, elements, timers):
        self.module = module
        self.elements = elements
        self.timers = timers

    @property
    def chain(self):
        return self.module.chain

    def advance_cycle(self):
        self.elements["advance-cycle-button"].dispatch("click", None)

    def toggle_info_page(self):
        self.elements["info-page-toggle-button"].dispatch("click", None)

    def toggle_achievements(self):
        self.elements["achievements-toggle-button"].dispatch("click", None)

    def toggle_changelog(self):
        self.elements["changelog-toggle-button"].dispatch("click", None)

    def invest_trade_link(self):
        self.elements["trade-link-invest-button"].dispatch("click", None)

    def invest_regional_trade(self):
        self.elements["regional-trade-invest-button"].dispatch("click", None)

    def invest_circularity(self, measure):
        self.elements[f"{measure}-invest-button"].dispatch("click", None)

    def invest_overseas_trade(self):
        self.elements["overseas-trade-invest-button"].dispatch("click", None)

    def reset_chain(self):
        self.elements["reset-chain-button"].dispatch("click", None)

    def select_goods_category(self, category):
        self.elements[f"goods-category-{category}-button"].dispatch("click", None)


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
    # game.py is split into loop_*.py modules next to it; each binds `document` and `setTimeout` from the
    # fake `js` at import, so every test needs fresh copies, exactly as it needs a fresh game.py.
    for name, module in list(sys.modules.items()):
        path = getattr(module, "__file__", None)
        if path and Path(path).resolve().parent == GAME_DIR:
            sys.modules.pop(name, None)


@pytest.fixture
def game_env():
    """Loads a brand-new game.py module against a fresh fake DOM.

    game.py runs setup() as a module-level side effect on import, so every
    test gets its own module object (and its own ChainState) rather than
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
