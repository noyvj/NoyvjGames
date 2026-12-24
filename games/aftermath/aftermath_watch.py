"""QI-56: watch mode. shared/watch-mode.js calls watch_start(), watch_step() every few seconds and watch_stop().

What is watched is a COPY of the run. The real run and the records a step can touch are set aside in
runstate.watch_real, get_state() hands back the snapshot taken before watching (so a save or autosave gets the
real game), and nothing is written to localStorage or counted toward an achievement while watching. The copy is
started again before its last event, so it never finishes a run: no knowledge, history or board entry.
The plain caretaker below only buys what a player could, then resolves the next event.
"""

import copy

import aftermath_runstate as runstate
import aftermath_savestate
from aftermath_model_run import RunState
from aftermath_renderer import render
from aftermath_savestate import get_state

WATCH_GROWTH = 6  # growth units the caretaker builds before it turns to resilience
WATCH_BUYS = 2  # units it may buy before one event
# Records the running game replaces or edits: the copy works on its own copies of them.
WATCH_STASHED = (
    "meta", "achievement_progress", "event_badges", "callout_message", "memory_just_formed",
    "curriculum_just_completed", "last_knowledge_preview", "reel_started", "reel_skipped",
)


def watch_is_active():
    return runstate.watch_active


def _new_copy():
    stash = runstate.watch_real
    for name in WATCH_STASHED:
        setattr(runstate, name, copy.deepcopy(stash[name]))
    real = stash["run"]
    if real.event_index >= len(real.schedule) - 1:  # nothing left to watch: show a fresh run of the same kind
        run = RunState(run_number=real.run_number, extended=real.extended, scenario=real.scenario)
    else:
        run = copy.deepcopy(real)
    run.timed, run.elapsed = False, 0.0
    runstate.run = run


def watch_start():
    """Sets the real run aside and starts watching a copy of it. True when watching."""
    if runstate.watch_active:
        return True
    stash = {name: getattr(runstate, name) for name in WATCH_STASHED + ("run",)}
    stash["snapshot"] = get_state()
    runstate.watch_real = stash
    runstate.watch_active = True
    _new_copy()
    render()
    return True


def watch_caretaker():
    """Buys for the next event, then resolves it. Returns the list of things bought, in words."""
    run = runstate.run
    bought = []
    for _ in range(WATCH_BUYS):
        if run.growth_capacity < WATCH_GROWTH and len(run.schedule) - run.event_index >= 3 and run.invest_growth(record=False):
            bought.append("growth")
        elif run.invest_resilience(record=False):
            bought.append("resilience")
        else:
            break
    run.resolve_next_event()
    return bought


def watch_step():
    """One event of the watched copy. Returns a short line saying what happened ("" when not watching)."""
    if not runstate.watch_active:
        return ""
    if runstate.run.event_index >= len(runstate.run.schedule) - 1:
        _new_copy()
        render()
        return "Starting again from your settlement."
    bought = watch_caretaker()
    render()
    what = "bought " + ", ".join(bought) if bought else "bought nothing"
    last = runstate.run.event_log[-1]
    event = last["type"].replace("_", " ")
    return (f"Event {runstate.run.event_index}: {what}. The {event} did {last['damage']:.0f} damage, "
            f"resources {runstate.run.resources:.0f}.")


def watch_stop():
    """Throws the watched copy away: the real run is back, exactly as it was."""
    if not runstate.watch_active:
        return True
    stash, runstate.watch_real = runstate.watch_real, None
    runstate.watch_active = False
    for name in WATCH_STASHED + ("run",):
        setattr(runstate, name, stash[name])
    render()
    return True


aftermath_savestate.stop_watching = watch_stop  # a loaded save ends watching first
