"""Last Line's engine modules are plain Python with no DOM, so the tests import them directly."""

import sys
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
SHARED_DIR = GAME_DIR.parents[1] / "shared"
for path in (GAME_DIR, GAME_DIR / "tools", SHARED_DIR, Path(__file__).resolve().parent):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

# tests/browser_helpers.py (the shared browser-test set-up): `base` is the fixture the browser tests take.
from browser_helpers import base  # noqa: E402,F401
