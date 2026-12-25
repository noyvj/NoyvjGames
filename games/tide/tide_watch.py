"""QI-56: watch mode. shared/watch-mode.js calls watch_start(), watch_step() every few seconds and watch_stop().

What is watched is a COPY of the real settlement. The real one is set aside: get_state() hands back the snapshot
taken at the start, the personal records held in memory are put back on stopping, and while watching nothing is
written to localStorage (tide_bridge) and no achievement is announced. The plain caretaker below only does what
a player could do, through the same methods the buttons call.
"""

import copy

import tide_loading
import tide_runstate as runstate
from tide_almanac import almanac_resync
from tide_charter import charter_resync
from tide_coastline import _resync_previous_flooded_rows
from tide_coasts import heritage_sites
from tide_renderer import render
from tide_rules import ACIDITY_FALL_PER_REDUCTION, ACIDITY_RISE_PER_OUTPUT, HERITAGE_UNPROTECTED, INVEST_LABELS
from tide_savestate import get_state

WATCH_MAX_BUYS = 3  # investments the caretaker may make in one season
WATCH_SEASONS = 60  # then the copy starts again from your settlement
WATCH_SPARE = 60  # funds left over after protecting a heritage site
_WATCH_MEMORY = ("almanac", "best_coastline_saved", "ghost_best", "ghost_baseline", "_previously_earned_ids")


def watch_is_active():
    return runstate.watch_active


def _resync():
    _resync_previous_flooded_rows()
    almanac_resync()
    charter_resync()


def _new_copy():
    twin = copy.deepcopy(runstate._watch_real["state"])
    twin.daily = None  # the copy never books a Daily Tide or a Harbor Trial result
    twin.trial = None
    runstate.state = twin
    runstate._watch_started_season = twin.season
    _resync()


def watch_start():
    """Sets the real settlement aside and starts watching a copy of it. True when watching."""
    if runstate.watch_active:
        return True
    snapshot = get_state()
    runstate._watch_real = {
        "state": runstate.state,
        "snapshot": snapshot,
        "memory": {name: copy.deepcopy(vars(runstate)[name]) for name in _WATCH_MEMORY},
    }
    runstate.watch_active = True
    _new_copy()
    render()
    return True


def _next_buy():
    state = runstate.state
    capacity = state.capacity
    if capacity["output"] * ACIDITY_RISE_PER_OUTPUT > capacity["reduction"] * ACIDITY_FALL_PER_REDUCTION:
        return "reduction"
    return "adaptation" if capacity["adaptation"] <= capacity["output"] else "output"


def watch_caretaker():
    """One season of decisions, then the season itself. Returns the list of things done, in words."""
    state = runstate.state
    done = []
    for site in heritage_sites(state.coastline):
        if (state.heritage.get(site["id"]) == HERITAGE_UNPROTECTED and state.funds >= site["cost"] + WATCH_SPARE
                and state.protect_heritage(site["id"])):
            done.append(f"protected the {site['name'].lower()}")
            break
    bought = {}
    for _ in range(WATCH_MAX_BUYS):
        pick = _next_buy()
        if not state.invest(pick):
            break
        bought[pick] = bought.get(pick, 0) + 1
    done.extend(f"put {count} into {INVEST_LABELS[pick]}" for pick, count in bought.items())
    state.advance_season()
    return done


def watch_step():
    """One season of the watched copy. Returns a short line saying what happened ("" when not watching)."""
    if not runstate.watch_active:
        return ""
    if runstate.state.season - runstate._watch_started_season >= WATCH_SEASONS:
        _new_copy()
        render()
        return "Starting again from your settlement."
    played = runstate.state.season
    done = watch_caretaker()
    render()
    what = ", ".join(done[:2]) if done else "saved up"
    return f"Season {played}: {what}. Acidity {runstate.state.acidity:.1f}, {runstate.state.rows_dry_count()} rows dry."


def watch_stop():
    """Throws the watched copy away: the real settlement is back, exactly as it was."""
    if not runstate.watch_active:
        return True
    real = runstate._watch_real
    runstate.state = real["state"]
    vars(runstate).update(real["memory"])
    runstate.watch_active = False
    runstate._watch_real = None
    _resync()
    render()
    return True


tide_loading.stop_watching = watch_stop
