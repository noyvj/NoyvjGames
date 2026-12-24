"""QI-56: watch mode. shared/watch-mode.js calls watch_start(), watch_step() every few seconds and watch_stop().

What is watched is a COPY of the real grid, set aside exactly the way the practice sandbox sets it aside
(runstate.sandbox_active stays True), so every guard the sandbox already has applies: a save, an autosave or a
leaderboard read gets the real grid, and nothing earns an achievement or touches the career. It is not the
sandbox, though: funds are finite and disruptions happen (runstate.watch_active switches the sandbox's extras
off). The copy gets a seed of its own, so watching is never a free look at your run's coming rounds. The plain
caretaker below only does what a player could do, through the same methods the buttons call.
"""

import copy

import grid_runstate as runstate
from grid_handlers_play import sandbox_leave
from grid_renderer import render
from grid_rules import PLANT_CAPACITY, PLANT_LABEL, PLANT_TYPES, new_run_seed
from grid_sandbox import _SANDBOX_STASHED, _sandbox_fresh_globals, _sandbox_notify_page, _sandbox_restore_real
from grid_savegame import get_state

WATCH_CLEAN = ("solar", "wind", "hydro", "nuclear")
WATCH_MAX_BUILDS = 4  # plants the caretaker may build in one round
WATCH_MAINTAIN_AT = 50  # wear percent
WATCH_ROUNDS = 60  # then the copy starts again from your grid


def watch_is_active():
    return runstate.watch_active


def _new_copy():
    real = runstate._sandbox_real
    twin = copy.deepcopy(real["state"])
    twin.seed = new_run_seed()
    twin.daily_date = ""
    runstate.state = twin
    vars(runstate).update(_sandbox_fresh_globals())
    runstate.career = copy.deepcopy(real["globals"]["career"])
    runstate.watch_started_round = twin.round_number


def watch_start():
    """Sets the real grid aside and starts watching a copy of it. True when watching."""
    if runstate.watch_active:
        return True
    if runstate.sandbox_active:  # leave the sandbox first: the copy is of the real game
        sandbox_leave()
    snapshot = get_state()
    runstate._sandbox_real = {
        "state": runstate.state,
        "snapshot": snapshot,
        "earned": list(snapshot["achievements_earned"]),
        "globals": {name: vars(runstate)[name] for name in _SANDBOX_STASHED},
    }
    runstate.sandbox_active = True
    runstate.watch_active = True
    _new_copy()
    render()
    _sandbox_notify_page()
    return True


def _cheapest(types):
    """The plant of these types that can be built right now with the lowest price per unit of capacity, or None."""
    state = runstate.state
    able = [t for t in types if state.plant_cost(t) <= state.funds and not state.build_block_reason(t)]
    return min(able, key=lambda t: state.plant_cost(t) / PLANT_CAPACITY[t]) if able else None


def watch_caretaker():
    """One round of decisions, then the round itself. Returns the list of things done, in words."""
    state = runstate.state
    done = []
    if state.policy_lever_available:
        state.decline_policy()
    if state.grant_offer is not None:
        state.decline_grant()
    if state.prep_pending():
        state.skip_prep()
    target = state.demand + state.demand_growth_this_round() + state.boss_spike()
    built = {}
    for _ in range(WATCH_MAX_BUILDS):
        if state.total_capacity() >= target:
            break
        pick = _cheapest(WATCH_CLEAN) or _cheapest(("gas",))
        if pick is None or not state.build_plant(pick):
            break
        built[pick] = built.get(pick, 0) + 1
    done.extend(f"built {count} {PLANT_LABEL[plant]}" for plant, count in built.items())
    for plant in PLANT_TYPES:
        if (state.plant_counts[plant] and state.wear_percent(plant) >= WATCH_MAINTAIN_AT
                and state.funds >= state.maintenance_cost(plant) and state.maintain_plant(plant)):
            done.append(f"maintained {PLANT_LABEL[plant]}")
    state.advance_round()
    if state.last_event is not None:
        done.append("took a disruption")
    return done


def watch_step():
    """One round of the watched copy. Returns a short line saying what happened ("" when not watching)."""
    if not runstate.watch_active:
        return ""
    if runstate.state.round_number - runstate.watch_started_round >= WATCH_ROUNDS:
        _new_copy()
        render()
        return "Starting again from your grid."
    played = runstate.state.round_number
    done = watch_caretaker()
    render()
    what = ", ".join(done[:3]) if done else "nothing needed building"
    return f"Round {played}: {what}. Demand {runstate.state.demand:g}, capacity {runstate.state.total_capacity():g}."


def watch_stop():
    """Throws the watched copy away: the real grid is back, exactly as it was."""
    if not runstate.watch_active:
        return True
    _sandbox_restore_real()
    render()
    _sandbox_notify_page()
    return True
