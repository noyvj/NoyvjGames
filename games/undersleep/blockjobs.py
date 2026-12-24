"""The jobs on one block that the Desktop menu offers: put it on tomorrow's ring too, lock it where it is, or cut it in two."""

import day as planner
import runs
import schedule
import week
from blocks import BLOCKS, STEP, clock
from world import number


def _pick(req):
    _char, run = planner.active()
    index = number(req.get("i"), 0, len(run["plan"]) - 1)
    if run["pending"] is not None or index is None:
        return run, None
    return run, index


GONE = (False, "That block is not there.")


def duplicate(req):
    run, index = _pick(req)
    if index is None:
        return GONE
    block = list(run["plan"][index])
    new_routine = "week" not in run
    plans = week.ensure(run)
    tomorrow = plans[str((week.weekday(run) + 1) % runs.WEEKDAYS)]
    if block not in tomorrow:
        other = schedule.clash(tomorrow, block)
        if other or len(tomorrow) >= schedule.MAX_BLOCKS:
            return False, "Tomorrow already has something at that time."
        tomorrow.append(block)
    words = "%s is on tomorrow's ring." % BLOCKS[block[0]]["label"]
    if new_routine:
        words += " Each weekday now keeps its own ring."
    return words


def lock(req):
    run, index = _pick(req)
    if index is None:
        return GONE
    block = list(run["plan"][index])
    locks = run.get("locks", [])
    name = BLOCKS[block[0]]["label"]
    if block in locks:
        locks.remove(block)
        if not locks:
            del run["locks"]
        return "%s is unlocked." % name
    run["locks"] = (locks + [block])[-200:]
    return "%s is locked at %s." % (name, clock(block[1]))


def split(req):
    run, index = _pick(req)
    if index is None:
        return GONE
    kind, start, length = run["plan"][index]
    if runs.pinned(run, run["plan"][index]):
        return False, planner.LOCKED
    first = length // 2 // STEP * STEP
    shortest = BLOCKS[kind]["shortest"]
    if first < shortest or length - first < shortest:
        return False, "%s is too short to cut in two." % BLOCKS[kind]["label"]
    if len(run["plan"]) >= schedule.MAX_BLOCKS:
        return False, "The day is full. Remove a block first."
    run["plan"][index] = [kind, start, first]
    run["plan"].insert(index + 1, [kind, (start + first) % 1440, length - first])
    return "%s is now two blocks." % BLOCKS[kind]["label"]


ACTIONS = {"duplicate": duplicate, "lock": lock, "split": split}
