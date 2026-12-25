"""QI-56: watch mode. shared/watch-mode.js calls watch_start(), watch_step() every few seconds and watch_stop().

The clock keeps ticking while you watch, so the game on screen is played as a copy: the real game is frozen as
save data first, get_state() hands that back (a save or autosave gets the real game), achievements, the ghost,
capsules, the weekly challenge and localStorage writes are all off, and stopping puts the frozen game back the
way a Scarcity Run does. The plain caretaker below only does what a player could: click, buy one building and
travel between worlds you have opened.
"""

import copy
import json

import sol_runstate as runstate
import sol_session
from sol_achievements import recent_trophies
from sol_actions import _buy_generator, _buy_recycler, _mine, _travel_to
from sol_ft import home_world, world_open
from sol_rules import PLANET_DISPLAY_NAMES, PLANETS, planet_state
from sol_run import _full_render
from sol_savestate import serialize_state
from sol_scarcity_run import _apply_state_data

WATCH_CLICKS = 8  # hand-mined clicks in one step
WATCH_STAY = 4  # steps on one world before moving on
WATCH_STEPS = 60  # then the copy starts again from your game
# Things a save does not carry but playing changes.
WATCH_KEPT = (
    "best_click_streak", "megaprojects_all_ever", "_departure_snapshots", "_doctrine_fired_counts",
    "_doctrine_last_fired", "_doctrine_relief_ready",
)


def watch_is_active():
    return runstate.watch_active


def _restore():
    """Puts the frozen game back."""
    frozen = runstate.watch_real
    _apply_state_data(json.loads(frozen["save"]))
    recent_trophies[:] = frozen["trophies"]
    for name in WATCH_KEPT:
        setattr(runstate, name, copy.deepcopy(frozen["kept"][name]))


def watch_start():
    """Freezes the real game and starts watching. False during a Scarcity Run (leave it first)."""
    if runstate.watch_active:
        return True
    if runstate._scarcity is not None:
        return False
    runstate.watch_real = {
        "save": json.dumps(serialize_state()),
        "trophies": list(recent_trophies),
        "kept": {name: copy.deepcopy(getattr(runstate, name)) for name in WATCH_KEPT},
    }
    runstate.watch_active = True
    runstate.watch_steps = 0
    return True


def _next_world(current):
    open_worlds = [p for p in PLANETS if world_open(p)]  # a Mars or Venus start has no Earth at first
    if current not in open_worlds:
        return home_world()
    return open_worlds[(open_worlds.index(current) + 1) % len(open_worlds)]


def watch_step():
    """One move in the watched copy. Returns a short line saying what happened ("" when not watching)."""
    if not runstate.watch_active:
        return ""
    if runstate.watch_steps >= WATCH_STEPS:
        _restore()
        runstate.watch_steps = 0
        _full_render()
        return "Starting again from your game."
    runstate.watch_steps += 1
    planet = runstate.current_planet
    if planet not in PLANETS or (runstate.watch_steps % WATCH_STAY == 0 and _next_world(planet) != planet):
        planet = _next_world(planet)
        _travel_to(planet)
        _full_render()
        return f"Travelled to {PLANET_DISPLAY_NAMES.get(planet, planet)}."
    for _ in range(WATCH_CLICKS):
        _mine(planet)
    state = planet_state[planet]
    before = (state["generator_count"], state["recycler_count"])
    if state["ecology_health"] < 70 or state["recycler_count"] * 2 < state["generator_count"]:
        _buy_recycler(planet)
    else:
        _buy_generator(planet)
    if state["recycler_count"] > before[1]:
        did = "mined and added a recycler"
    elif state["generator_count"] > before[0]:
        did = "mined and added a generator"
    else:
        did = "mined"
    return f"{PLANET_DISPLAY_NAMES.get(planet, planet)}: {did}. Ecology {state['ecology_health']:.0f}%."


def watch_stop():
    """Throws the watched copy away: the real game is back."""
    if not runstate.watch_active:
        return True
    _restore()
    runstate.watch_real = None
    runstate.watch_active = False
    _full_render()
    return True


sol_session.stop_watching = watch_stop  # a loaded save ends watching first
