"""The browser set-up every game shares (shared/tests/game_browser.py): `base`, `open_game`, `READY`, `ROOT`."""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[3] / "shared" / "tests"))

from game_browser import READY, ROOT, base, open_game  # noqa: E402,F401
