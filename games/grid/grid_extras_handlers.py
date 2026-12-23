"""Click handlers for the newer features (GC-27 challenges, then the market, R&D lab, storms ...), and the one function that
attaches their listeners. Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.
"""

from js import document
from pyodide.ffi import create_proxy

import grid_runstate as runstate
from grid_rules import CHALLENGE_ORDER
from grid_renderer import render


def on_cycle_challenge(event=None):
    """GC-27: cycle none -> Net-Zero Sprint -> Coal Forever -> Frugal -> Nuclear Renaissance -> none (before the first build)."""
    options = [""] + list(CHALLENGE_ORDER)
    nxt = options[(options.index(runstate.state.challenge) + 1) % len(options)]
    runstate.state.set_challenge(nxt)
    render()


def wire_extras_listeners():
    """Called once from setup() in game.py."""
    document.getElementById("challenge-cycle-button").addEventListener("click", create_proxy(on_cycle_challenge))
