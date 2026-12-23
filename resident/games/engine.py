"""Loads Signal's DOM-free Python engine (games/signal/game.py) into a plain Python process.

The engine is a module-level singleton (its player state lives in signal_runstate), so there is ONE engine per
process and one game at a time. It is loaded the same way games/signal/tests/conftest.py loads it: the game
folder goes on sys.path, then game.py is imported under the name ``signal_game`` (not ``game``, which is too
generic). Nothing is fetched, nothing is written: the engine only reads its own achievements.json and
changelog.json, which sit next to it.
"""

import importlib.util
import os
import random
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SIGNAL_DIR = os.path.join(REPO_ROOT, "games", "signal")
SHARED_DIR = os.path.join(REPO_ROOT, "shared")  # signal_replay.py imports the shared replay module by plain name

_MODULE = None


def load_signal_engine():
    """Return the loaded engine module (loaded once per process, cached)."""
    global _MODULE
    if _MODULE is not None:
        return _MODULE
    if SIGNAL_DIR not in sys.path:
        sys.path.insert(0, SIGNAL_DIR)
    if SHARED_DIR not in sys.path:
        sys.path.insert(0, SHARED_DIR)
    sys.modules.pop("js", None)  # game code does an optional `import js`; under CPython it must fail cleanly
    spec = importlib.util.spec_from_file_location("signal_game", os.path.join(SIGNAL_DIR, "game.py"))
    module = importlib.util.module_from_spec(spec)
    sys.modules["signal_game"] = module
    spec.loader.exec_module(module)
    _MODULE = module
    return module


def fresh_engine(today, rng_seed=0):
    """The engine reset to a brand-new local player, with the clock fixed to ``today`` (a datetime.date) and the
    engine's random source seeded (it is only used to make new practice codes, which the adapter never asks for)."""
    module = load_signal_engine()
    module.reset_engine()
    module.set_clock(lambda: today)
    module.set_random_source(random.Random(rng_seed))
    return module
