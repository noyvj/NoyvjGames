"""QI-56: watch mode. shared/watch-mode.js calls watch_start(), watch_step() every few seconds and watch_stop().

What is watched is a COPY of the real settlement, set aside exactly the way the practice sandbox sets it aside
(runstate.sandbox_active stays True), so every guard the sandbox already has applies: a save, an autosave or a
leaderboard read gets the real settlement, nothing earns an achievement, and no browser storage is written. It is
not the sandbox, though: no free resources and no safety net (runstate.watch_active switches sandbox.relief off).
The plain caretaker in watch.py makes the decisions a player would make, through the same engine methods.
"""

import copy
import time

import save
import transition
import watch

import continuum_runstate as runstate
from continuum_advance import on_advance_season
from continuum_base import current_effects
from continuum_founders import sync_name_input
from continuum_progress import on_advance_era
from continuum_renderer import render
from continuum_savestate import _SANDBOX_STASHED, _sandbox_restore_real, _sandbox_swap_in, get_state


def watch_is_active():
    return runstate.watch_active


def watch_start():
    """Sets the real settlement aside and starts watching a copy of it. True when watching."""
    if runstate.watch_active:
        return True
    if runstate.sandbox_active:  # leave the practice sandbox first: the watched copy is of the real game
        _sandbox_restore_real()
    snapshot = get_state()
    copy_campaign = save.Campaign()
    if not copy_campaign.load_dict(copy.deepcopy(snapshot)):
        return False
    if copy_campaign.revisiting is not None:
        copy_campaign.exit_revisit()
    copy_campaign.ui.pop("orders", None)  # the caretaker is in charge, not the standing orders
    runstate._sandbox_real = {
        "campaign": runstate.campaign,
        "snapshot": snapshot,
        "earned": list(snapshot["achievements_earned"]),
        "globals": {name: vars(runstate)[name] for name in _SANDBOX_STASHED},
        "compare": [],
    }
    runstate.sandbox_active = True
    runstate.watch_active = True
    _sandbox_swap_in(copy_campaign)
    runstate.sim_speed = 0  # the clock stays still: watch_step() is what moves time
    runstate.season_progress = 0.0
    runstate._rewind_snapshot = None
    runstate.found_status = ""
    sync_name_input()
    render()
    return True


def watch_step():
    """One season of the watched copy. Returns a short line saying what happened ("" when not watching)."""
    if not runstate.watch_active:
        return ""
    line = watch.tend(runstate.state, runstate.tree, current_effects(), runstate.campaign.ui)
    if transition.transition_ready(runstate.state, runstate.tree, current_effects()):
        on_advance_era()
    on_advance_season()
    return f"Season {runstate.state.season}. {line}"


def watch_stop():
    """Throws the watched copy away: the real settlement is back, exactly as it was, and paused."""
    if not runstate.watch_active:
        return True
    _sandbox_restore_real()
    runstate._last_tick = time.time()  # watching is not play time
    render()
    return True
