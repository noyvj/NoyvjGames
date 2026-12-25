"""Which small thing happens today, and what the two answers do. Nothing is random: the day number and the run decide, and the game
prefers things this player has not seen yet, so every event can be met."""

import zlib

import day as planner
import runs
import world
from events_1 import EVENTS_1
from events_2 import EVENTS_2
from world import S, number

EVENTS = EVENTS_1 + EVENTS_2
story_day = lambda: False          # replaced by story: a day with a story card has no other question
BY_ID = {e[0]: e for e in EVENTS}


def _seen(data):
    if not isinstance(data, dict):
        return None
    return {k: n for k, v in data.items() for n in [number(v, 1, 10 ** 6)] if k in BY_ID and n}


world.keep("seen", dict, _seen)


def order(run_key, day_number, event_id):
    return zlib.crc32(("%s:%d:%s" % (run_key, day_number, event_id)).encode("utf-8"))


def fits(when, char, run, plan_kinds, day_number):
    if when is None:
        return True
    if when == "chain":
        return False
    if when == "work":
        return bool(plan_kinds & {"work", "deep", "meeting"})
    if when == "weekend":
        return (day_number - 1) % 7 >= 5
    if when == "tired":
        return run["body"]["energy"] < 45
    return when in plan_kinds


def pick(char, run, run_key):
    """The event id for the day about to be lived, or None on a quiet day. A follow-up that is due comes first."""
    number_today = run["body"]["day"] + 1
    due = [f for f in run["follow"] if f[0] <= number_today]
    if due:
        run["follow"].remove(due[0])
        return due[0][1]
    if number_today > 1 and order(run_key, number_today, "quiet") % 5 == 0:
        return None
    kinds = {b["kind"] for b in planner.lived_day(char, run)[0]}
    queued = {f[1] for f in run["follow"]}
    choices = [e for e in EVENTS if fits(e[3], char, run, kinds, number_today) and e[0] not in queued]
    return min(choices, key=lambda e: (S["seen"].get(e[0], 0), order(run_key, number_today, e[0])))[0]


def before_run(char, run):
    if S["mode"] == "story" and story_day():
        return None
    event = pick(char, run, runs.key_for(S["mode"], char))
    return "ev:" + event if event else None


def question(char, run):
    pending = run["pending"]
    if not pending or not pending.startswith("ev:") or pending[3:] not in BY_ID:
        return None
    event = BY_ID[pending[3:]]
    name = runs.name_of(char)
    return {"id": pending, "title": event[1], "text": event[2].format(name=name), "choices": [event[4][0], event[5][0]], "action": "choose"}


def choose(req):
    char, run = planner.active()
    if not run["pending"] or not run["pending"].startswith("ev:") or run["pending"][3:] not in BY_ID:
        return False, "There is nothing to answer."
    index = number(req.get("i"), 0, 1)
    if index is None:
        return False, "Pick one of the two answers."
    event = BY_ID[run["pending"][3:]]
    _label, after, effects, follow = event[4 + index]
    S["seen"][event[0]] = S["seen"].get(event[0], 0) + 1
    if follow and not any(f[1] == follow[0] for f in run["follow"]):
        run["follow"].append([run["body"]["day"] + 1 + follow[1], follow[0]])
    run["pending"] = None
    return planner.finish(char, run, effects, [after.format(name=runs.name_of(char))])


def view_part(view, char, run):
    view["pending"] = question(char, run)
    view["events_seen"] = len(S["seen"])
    view["events_total"] = len(EVENTS)


planner.before_run.append(before_run)
ACTIONS = {"choose": choose}
