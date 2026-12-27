"""Overheard at the Stove's engine modules are plain Python with no DOM, so the tests import them directly."""

import sys
from pathlib import Path

import pytest

GAME_DIR = Path(__file__).resolve().parent.parent
ROOT = GAME_DIR.parent.parent
for path in (GAME_DIR, GAME_DIR / "tools", Path(__file__).resolve().parent, ROOT / "shared", ROOT / "shared" / "tests"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from browser_helpers import base  # noqa: E402,F401  (fixture for the browser tests)


@pytest.fixture
def kit():
    import game
    import rules
    return game, rules, GAME_DIR
