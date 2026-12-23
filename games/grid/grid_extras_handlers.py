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


def on_fund_retraining(event=None):
    """GC-14: spend funds to raise the town's support (and end a protest)."""
    runstate.state.fund_retraining()
    render()


def on_toggle_town_phased(event=None):
    runstate.state.toggle_town_phased()
    render()


def on_toggle_storm_season(event=None):
    """GC-24: switch the opt-in storm season on or off."""
    runstate.state.toggle_storm_season()
    render()


def on_insulate_for_storm(event=None):
    runstate.state.insulate_for_storm()
    render()


def _make_rnd_handler(plant_type):
    def handler(event=None):
        """GC-20: one research try on this plant type."""
        runstate.state.invest_rnd(plant_type)
        render()
    return handler


def on_toggle_market(event=None):
    """GC-18: switch the opt-in energy market on or off."""
    runstate.state.toggle_market()
    render()


def on_sign_contract(event=None):
    runstate.state.sign_contract()
    render()


def wire_extras_listeners():
    """Called once from setup() in game.py."""
    document.getElementById("challenge-cycle-button").addEventListener("click", create_proxy(on_cycle_challenge))
    document.getElementById("storm-toggle-button").addEventListener("click", create_proxy(on_toggle_storm_season))
    document.getElementById("storm-insulate-button").addEventListener("click", create_proxy(on_insulate_for_storm))
    for plant_type in ("solar", "wind", "hydro"):
        document.getElementById(f"rnd-{plant_type}-button").addEventListener("click", create_proxy(_make_rnd_handler(plant_type)))
    document.getElementById("market-toggle-button").addEventListener("click", create_proxy(on_toggle_market))
    document.getElementById("market-contract-button").addEventListener("click", create_proxy(on_sign_contract))
    document.getElementById("town-retrain-button").addEventListener("click", create_proxy(on_fund_retraining))
    document.getElementById("town-phased-button").addEventListener("click", create_proxy(on_toggle_town_phased))
