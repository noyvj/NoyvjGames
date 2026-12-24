"""Suggestions, only when asked: a nudge, then a specific idea, then a button that does it. Nothing is taken away by asking."""

import curve
import day as planner
import runs
import schedule
import sim
from blocks import BLOCKS, clock
from world import S, number

_RUNG = {}          # (run key, day) -> how far down the ladder; not saved


def best_start(plan, fixed, index, body):
    """The start (minutes) that suits plan[index] best without overlapping anything, preferring the smallest move."""
    kind, start, length = plan[index]
    taken = [f[:3] for f in fixed]
    best = None
    for offset in range(96):
        candidate = (start + offset * 15) % 1440
        block = [kind, candidate, length]
        if schedule.clash(plan, block, index) or schedule.clash(taken, block):
            continue
        fit = sim.block_fit(dict(kind=kind, start=candidate, length=length), body)
        rank = (fit, -curve.gap(candidate, start))
        if best is None or rank > best[0]:
            best = (rank, candidate, fit)
    return None if best is None else (best[1], best[2])


def idea(char, run):
    """(nudge, hint, change) for the plan on screen. `change` is a function that applies it, or None."""
    plan, body = run["plan"], run["body"]
    fixed = planner.fixed(char, run)
    day = schedule.compose(plan, fixed)[0]
    kinds = {b["kind"] for b in day}
    sleep_min = sum(b["length"] for b in day if b["kind"] in ("sleep", "nap"))
    wake = curve.wrap(curve.REFERENCE_WAKE + body["shift"]) // 15 * 15

    def add(kind, start, length):
        def change():
            taken = [f[:3] for f in fixed]
            spot = start
            if schedule.clash(plan + taken, [kind, spot, length]):
                spot = schedule.free_start(plan + taken, length, start)
            if spot is None:
                return "There is no gap long enough. Shorten something first."
            plan.append([kind, spot, length])
            return "%s added at %s." % (BLOCKS[kind]["label"], clock(spot))
        return change

    if sleep_min < 420:
        return ("Sleep is the short side of this day.",
                "Around seven and a half hours, ending near %s, would sit well with your clock." % clock(wake),
                _sleep(run, fixed, wake))
    worst = None
    for i, block in enumerate(plan):
        if (block[0] in ("work", "deep", "meeting", "sleep", "exercise", "hobby") and not runs.pinned(run, block)
                and not schedule.clash([f[:3] for f in fixed], block)):
            fit = sim.block_fit(dict(kind=block[0], start=block[1], length=block[2]), body)
            found = best_start(plan, fixed, i, body)
            if found and found[1] - fit >= 12 and (worst is None or found[1] - fit > worst[0]):
                worst = (found[1] - fit, i, found[0])
    if worst:
        _gain, i, start = worst
        kind = plan[i][0]

        def change():
            plan[i] = [kind, start, plan[i][2]]
            return "%s moved to %s." % (BLOCKS[kind]["label"], clock(start))

        return ("%s is not sitting at its best hour." % BLOCKS[kind]["label"], "Try %s at %s." % (BLOCKS[kind]["label"], clock(start)), change)
    if "meal" not in kinds:
        return ("Nobody has eaten today.", "A meal soon after waking is a gentle start.", add("meal", (wake + 30) % 1440, 45))
    if not kinds & {"walk", "friends", "hobby", "rest", "cook", "bath"}:
        return ("This day has no soft bit.", "A short daylight walk would help the mood.", add("walk", (wake + 60) % 1440, 30))
    if "walk" not in kinds:
        return ("A little daylight goes a long way.", "A half hour walk early on would suit this day.", add("walk", (wake + 60) % 1440, 30))
    return ("This day already looks good.", "Keep the same times and Rhythm will climb on its own.", None)


def _sleep(run, fixed, wake):
    plan = run["plan"]

    def change():
        start = (wake - 480) % 1440 // 15 * 15
        night = schedule.cells(["sleep", start, 480])
        locked = [b for b in plan if runs.pinned(run, b)]
        keep = [b for b in plan if runs.pinned(run, b) or (b[0] != "sleep" and not schedule.cells(b) & night)]
        if schedule.clash([f[:3] for f in fixed] + locked, ["sleep", start, 480]):
            spot = schedule.free_start(keep + [f[:3] for f in fixed], 450, wake)
            if spot is None:
                return "There is no gap long enough for a full night. Shorten something first."
            plan[:] = keep + [["sleep", spot, 450]]
            return "Sleep added at %s." % clock(spot)
        plan[:] = keep + [["sleep", start, 480]]
        return "Sleep set from %s to %s. Anything it overlapped was taken off." % (clock(start), clock(wake))
    return change


def _key():
    char, run = planner.active()
    return ("%s:%s" % (S["mode"], char), run["body"]["day"]), char, run


def hint(_req):
    key, _char, _run = _key()
    _RUNG[key] = min(3, _RUNG.get(key, 0) + 1)
    return ""


def apply_hint(_req):
    key, char, run = _key()
    if run["pending"]:
        return False, "Answer the question first."
    change = idea(char, run)[2]
    if change is None:
        return False, "There is nothing to change."
    _RUNG.pop(key, None)
    return change()


def view_part(view, char, run):
    rung = number(_RUNG.get(("%s:%s" % (S["mode"], char), run["body"]["day"])), 1, 3, 0)
    nudge, words, change = idea(char, run)
    view["hint"] = {"rung": rung, "nudge": nudge if rung >= 1 else "", "hint": words if rung >= 2 else "", "apply": rung >= 3 and change is not None}


ACTIONS = {"hint": hint, "apply_hint": apply_hint}
