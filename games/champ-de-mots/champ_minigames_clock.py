"""Opt-in study clocks: the one place a plain study tool (the focus timer, the mock exam) gets a clock.
The farm's own modules never count time (test_polish pins that); like every arcade game they ask the minigame side. A
clock is a plain counter that clock_tick() moves once a second; the page's one-second JS tick calls it (boot.js), so
Python still owns no real-world timing. Nothing here ever costs the player anything: a clock only counts, and stopping
one loses nothing.
Part of the split of the old single-file minigames.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

_RUNS = {}       # name -> {"seconds": int, "limit": int or None}
_LISTENERS = {}  # name -> callable(finished): called once a second while that clock runs, and when it finishes


def clock_start(name, limit=None):
    """Start (or restart) a clock. `limit` is a length in seconds for a countdown, or None to count up."""
    _RUNS[name] = {"seconds": 0, "limit": int(limit) if limit else None}


def clock_stop(name):
    """Stop a clock; returns the seconds it had counted (0 when it was not running)."""
    run = _RUNS.pop(name, None)
    return run["seconds"] if run else 0


def clock_active(name):
    return name in _RUNS


def clock_seconds(name):
    run = _RUNS.get(name)
    return run["seconds"] if run else 0


def clock_remaining(name):
    run = _RUNS.get(name)
    if not run or run["limit"] is None:
        return None
    return max(0, run["limit"] - run["seconds"])


def clock_listen(name, listener):
    _LISTENERS[name] = listener


def any_clock_active():
    return bool(_RUNS)


def clock_tick(event=None):
    """Called once a second by the page. Moves every running clock on; a countdown that reaches its limit is removed
    and its listener is told it finished."""
    for name in list(_RUNS):
        run = _RUNS[name]
        run["seconds"] += 1
        finished = run["limit"] is not None and run["seconds"] >= run["limit"]
        if finished:
            del _RUNS[name]
        listener = _LISTENERS.get(name)
        if listener is not None:
            listener(finished)
