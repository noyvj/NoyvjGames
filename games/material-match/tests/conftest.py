"""Material Match's engine modules are plain Python with no DOM, so the tests import them directly."""

import sys
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
TESTS_DIR = Path(__file__).resolve().parent
for path in (GAME_DIR, GAME_DIR / "tools", TESTS_DIR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from browser_helpers import base  # noqa: E402,F401  (fixture for the browser tests)
