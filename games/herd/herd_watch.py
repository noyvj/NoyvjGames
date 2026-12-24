"""QI-56: watch mode. shared/watch-mode.js calls watch_start(), watch_step() every few seconds and watch_stop().

What is watched is a COPY of the real farm, set aside exactly the way the practice sandbox sets it aside
(runstate.sandbox_active stays True), so every guard the sandbox already has applies: a save, an autosave or a
leaderboard read gets the real farm, and nothing earns an achievement, a medal or a record or writes to
localStorage. It is not the sandbox, though: funds are finite (runstate.watch_active switches the sandbox's
extras off). The plain caretaker below only does what a player could do, through the same methods the buttons
call.
"""

import copy

import herd_runstate as runstate
from herd_handlers_panels import sandbox_leave
from herd_renderer import render
from herd_rules import DECOUPLING_MEASURES, MIN_COUPLING_RATIO
from herd_sandbox import (
    _SANDBOX_COPIED, _SANDBOX_STASHED, _sandbox_fresh_globals, _sandbox_notify_page, _sandbox_restore_real,
)
from herd_savegame import get_state

WATCH_MAX_GROWTH = 2  # herd units the caretaker may buy in one round
WATCH_ROUNDS = 50  # then the copy starts again from your farm
_WATCH_ALSO_STASHED = ("rivals_beaten", "challenge_medals")


def watch_is_active():
    return runstate.watch_active


def _new_copy():
    real = runstate._sandbox_real
    for name in _SANDBOX_COPIED + _WATCH_ALSO_STASHED:
        vars(runstate)[name] = copy.deepcopy(real["globals"][name])
    vars(runstate).update(_sandbox_fresh_globals())
    runstate.farm = copy.deepcopy(real["farm"])
    runstate.farm.undo_snapshot = None
    runstate.farm.event_active = False
    runstate.watch_started_round = runstate.farm.round_number


def watch_start():
    """Sets the real farm aside and starts watching a copy of it. True when watching."""
    if runstate.watch_active:
        return True
    if runstate.sandbox_active:  # leave the sandbox first: the copy is of the real game
        sandbox_leave()
    snapshot = get_state()
    stash = {name: vars(runstate)[name] for name in _SANDBOX_STASHED + _WATCH_ALSO_STASHED}
    runstate._sandbox_real = {
        "farm": runstate.farm, "snapshot": snapshot, "earned": list(snapshot["achievements_earned"]), "globals": stash,
    }
    runstate.sandbox_active = True
    runstate.watch_active = True
    _new_copy()
    render()
    _sandbox_notify_page()
    return True


def watch_caretaker():
    """One round of decisions, then the round itself. Returns the list of things done, in words."""
    farm = runstate.farm
    done = []
    if farm._efficiency_coupling_ratio() > MIN_COUPLING_RATIO + 1e-9:
        measure = min(DECOUPLING_MEASURES, key=lambda m: farm.decoupling_investment[m])
        if farm.invest_decoupling(measure):
            done.append(f"bought {DECOUPLING_MEASURES[measure]['label']}")
    grown = 0
    while grown < WATCH_MAX_GROWTH and farm.grow_herd():
        grown += 1
    if grown:
        done.append(f"added {grown} to the herd")
    farm.advance_round()
    farm.just_audit = None
    return done


def watch_step():
    """One round of the watched copy. Returns a short line saying what happened ("" when not watching)."""
    if not runstate.watch_active:
        return ""
    if runstate.farm.round_number - runstate.watch_started_round >= WATCH_ROUNDS:
        _new_copy()
        render()
        return "Starting again from your farm."
    played = runstate.farm.round_number
    done = watch_caretaker()
    render()
    what = ", ".join(done) if done else "saved up"
    return f"Round {played}: {what}. Herd {runstate.farm.herd_size}, methane {runstate.farm.methane:.0f}."


def watch_stop():
    """Throws the watched copy away: the real farm is back, exactly as it was."""
    if not runstate.watch_active:
        return True
    _sandbox_restore_real()
    render()
    _sandbox_notify_page()
    return True
