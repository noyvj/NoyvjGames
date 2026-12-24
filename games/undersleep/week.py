"""A weekly routine, made only when the player asks for one: each weekday (the day number, counted in sevens) keeps its own
ring. Until then the ring simply carries over, as it always has. Once it exists, finishing a day files the ring under that weekday
and puts tomorrow's on. The day on the ring is always the live one: `run["plan"]`."""

import day as planner
import render
import runs
import schedule
import sim
from blocks import BLOCKS, clock, lasting
from world import S, number

NAMES = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def weekday(run):
    return run["body"]["day"] % runs.WEEKDAYS


def ensure(run):
    """The seven plans, made from today's ring if there are none. Today's entry is refreshed either way."""
    week = run.get("week")
    if week is None:
        week = run["week"] = {str(d): [list(b) for b in run["plan"]] for d in range(runs.WEEKDAYS)}
    week[str(weekday(run))] = [list(b) for b in run["plan"]]
    return week


def after_run(char, run, before, day, report):
    week = run.get("week")
    if not week:
        return
    week[str(before["day"] % runs.WEEKDAYS)] = [list(b) for b in run["plan"]]
    run["plan"] = [list(b) for b in week[str(weekday(run))]]


def _day_index(req):
    return number(req.get("day"), 0, runs.WEEKDAYS - 1)


def paste(req):
    """Put copied blocks on another day's ring: at their own times where free, otherwise in the next gap."""
    char, run = planner.active()
    d, items = _day_index(req), req.get("blocks")
    if run["pending"] is not None:
        return False, "Answer the question first."
    if d is None or not isinstance(items, list):
        return False, "Copy a block first, then choose a day."
    allowed = planner.allowed()
    wanted = [b for b in (schedule.valid_block(x) for x in items[:schedule.MAX_BLOCKS]) if b and b[0] in allowed]
    today = d == weekday(run)
    plan = run["plan"] if today else (run["week"][str(d)] if "week" in run else run["plan"])
    plan = [list(b) for b in plan]
    taken = [f[:3] for f in planner.fixed(char, run)] if today else []
    added = 0
    for block in wanted:
        if block in plan or len(plan) >= schedule.MAX_BLOCKS:
            continue
        if schedule.clash(plan + taken, block):
            spot = schedule.free_start(plan + taken, block[2], block[1])
            if spot is None:
                continue
            block = [block[0], spot, block[2]]
        plan.append(block)
        added += 1
    if not added:
        return False, "Nothing to add: %s already has it, or has no room." % NAMES[d]
    plans = ensure(run)
    if today:
        run["plan"] = plan
    plans[str(d)] = [list(b) for b in plan]
    return "Pasted %d %s onto %s." % (added, "block" if added == 1 else "blocks", NAMES[d])


def remove(req):
    _char, run = planner.active()
    d = _day_index(req)
    if run["pending"] is not None or d is None:
        return False, "That block is not there to remove."
    plan = run["plan"] if d == weekday(run) or "week" not in run else run["week"][str(d)]
    j = number(req.get("j"), 0, len(plan) - 1)
    if j is None:
        return False, "That block is not there to remove."
    if runs.pinned(run, plan[j]):
        return False, planner.LOCKED
    plans = ensure(run)
    plan = run["plan"] if d == weekday(run) else plans[str(d)]
    kind = plan.pop(j)[0]
    if d == weekday(run):
        plans[str(d)] = [list(b) for b in plan]
    return "%s removed from %s." % (BLOCKS[kind]["label"], NAMES[d])


def off(_req):
    _char, run = planner.active()
    if not run.pop("week", None):
        return False, "There is no weekly routine to turn off."
    return "Weekly routine off. Today's ring now carries over, day to day."


def view_part(view, char, run):
    today = weekday(run)
    view["routine"] = ("Weekly routine on: this is %s's ring." % NAMES[today]) if "week" in run else ""
    view["week"] = None
    if "week" not in S.get("want", ()):
        return
    phase = sim.phase_hours(run["body"])
    days = []
    for d in range(runs.WEEKDAYS):
        plan = run["plan"] if d == today or "week" not in run else run["week"][str(d)]
        blocks = [dict(kind=b[0], start=b[1], length=b[2], i=j) for j, b in enumerate(plan)]
        blocks.sort(key=lambda b: (b["start"], b["kind"]))
        days.append({"d": d, "name": NAMES[d], "today": d == today,
                     "ring": render.mini(blocks, phase, run["body"]["rhythm"]),
                     "blocks": [{"j": b["i"], "block": plan[b["i"]][:], "pinned": runs.pinned(run, plan[b["i"]]),
                                 "label": "%s %s %s" % (BLOCKS[b["kind"]]["icon"], BLOCKS[b["kind"]]["label"], clock(b["start"])),
                                 "lasting": lasting(b["length"])} for b in blocks]})
    view["week"] = {"routine": "week" in run, "days": days}


planner.after_run.append(after_run)
ACTIONS = {"week_paste": paste, "week_remove": remove, "week_off": off}
