"""The three-goals strip: the next three goals not yet done, from a fixed list, in any order, each with a count and a bar. Every goal
is a number you can already see on the page. Nothing is timed and nothing can be missed."""

import jobs
import parts

SERIES_OF = {set_id: [j["id"] for j in members] for set_id, _n, members in jobs.SETS}


def _flag(name):
    return lambda b: 1 if name in b.flags else 0


def _found(name):
    return lambda b: 1 if name in b.found else 0


def _set(set_id):
    return lambda b: len(b.jobs & set(SERIES_OF[set_id]))


def _hint_rung(b):
    return max(b.hints.values(), default=0)


GOALS = (
    ("glow", "First glow", "Light a lamp", _flag("lamp_lit"), 1),
    ("job1", "First job", "Finish any Workbench job", lambda b: len(b.jobs), 1),
    ("drawer7", "Half the drawer", "Meet 7 kinds of part", lambda b: len(b.met), 7),
    ("series", "Series", "Make a series circuit", _found("series"), 1),
    ("parallel", "Parallel", "Make a parallel circuit", _found("parallel"), 1),
    ("divider", "Divider", "Make a voltage divider", _found("divider"), 1),
    ("set-series", "Series jobs", "Finish the six Series jobs", _set("series"), 6),
    ("step", "Charge it", "Charge a capacitor to 90% with Step", _flag("charged"), 1),
    ("set-parallel", "Parallel jobs", "Finish the six Parallel jobs", _set("parallel"), 6),
    ("jobs10", "Ten jobs", "Finish 10 jobs", lambda b: len(b.jobs), 10),
    ("drawer14", "Full drawer", "Meet all 14 parts", lambda b: len(b.met), len(parts.ORDER)),
    ("found10", "Ten discoveries", "Find 10 named circuits", lambda b: len(b.found), 10),
    ("too-much", "Too much, then right", "See a part that would burn out, then fix it", _flag("too_much_fixed"), 1),
    ("set-divider", "Divider jobs", "Finish the six Divider jobs", _set("divider"), 6),
    ("set-switches", "Switch jobs", "Finish the six Switches jobs", _set("switches"), 6),
    ("opinion", "Second opinion", "Open all three hint steps on one job", _hint_rung, 3),
    ("set-time", "Time jobs", "Finish the six Time jobs", _set("time"), 6),
    ("jobs30", "Every job", "Finish all 30 jobs", lambda b: len(b.jobs), len(jobs.ALL)),
    ("found20", "Every discovery", "Find all 20 named circuits", lambda b: len(b.found), 20),
)


def all_goals(bench):
    out = []
    for gid, label, description, have, need in GOALS:
        n = min(have(bench), need)
        out.append({"id": gid, "label": label, "description": description, "have": n, "need": need, "done": n >= need})
    return out


def next_goals(bench, count=3):
    return [g for g in all_goals(bench) if not g["done"]][:count]
