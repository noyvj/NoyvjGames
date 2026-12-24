"""Binary Bakery's engine modules are plain Python with no DOM, so the tests import them directly."""

import sys
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
for path in (GAME_DIR, GAME_DIR / "tools", Path(__file__).resolve().parent):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
# shared/seed.py, which the Practice Counter uses (the page copies it into Pyodide next to the game's own modules).
_SHARED = GAME_DIR.parent.parent / "shared"
if str(_SHARED) not in sys.path:
    sys.path.append(str(_SHARED))

from browser_helpers import base  # noqa: E402,F401  (fixture for the browser tests)
