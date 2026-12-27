"""Hammer Order: put the jobs on a piece into an order that breaks no rule of the iron, walking between the smithy's stations as little as you can.
Rules module for shared/workshop_core.py; no DOM, no clock, no luck. Every rule is written out on the page.

A board is {"order": [step number, ...]}, the jobs chosen so far. A level's fields are in tools/make_levels.py."""

import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "piece", "pieces"
REWARD_TITLE, REWARD_TITLE_ONE = "The finished rack", "New piece on the rack"
BEST_WORDS = "with the fewest walks"

LABELS = {
    "first_solve": "No Cracks", "five_solves": "Steady Hammer", "one_chapter": "A Full Bench", "half_way": "Half the Rack",
    "all_solved": "Master of the Order", "own_hands": "Own Reckoning", "second_opinion": "Second Opinion", "best_one": "Short Step",
    "best_ten": "Tidy Feet", "best_all": "Not a Step Wasted", "every_chapter": "Every Kind of Work", "long_job": "The Long Job",
}
ABOUT = {
    "framing": "Iron remembers what was done to it. Punch before you bend, or it tears; some work must follow at once, some must never follow "
               "straight on. Every rule of each piece is written out for you.",
    "how": [
        "Tap a job to put it next in line. Tap a job in the line to take it out.",
        "Each rule shows whether it is kept, broken (a crack) or still waiting. A finished piece has every job in the line and no broken rule.",
        "Each job is done at a station. Every change of station between two jobs is one walk across the smithy.",
        "A best result makes as few walks as any sound order can. Keys: 1 to 8 add a job, U undoes, C clears, N goes on, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed: the iron waits.", "Nothing is lost: jobs come back out freely.", "No luck: every piece has a sound order.",
               "Every piece is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _long(workshop):
    return sum(1 for i in workshop.solved_ids if len(workshop.by_id[i]["steps"]) >= 8)


EXTRA = [("every_chapter", "Finish a piece in every chapter.", 4, _visited), ("long_job", "Finish 3 pieces of eight jobs.", 3, _long)]


def rule_state(level, order, rule):
    """"kept", "broken" or "waiting" for one rule against the jobs in line."""
    kind, a = rule["kind"], rule["a"]
    at = {step: i for i, step in enumerate(order)}
    full = len(order) == len(level["steps"])
    if kind == "first":
        return "waiting" if not order else "kept" if order[0] == a else "broken"
    if kind == "last":
        if a not in at:
            return "waiting"
        if at[a] != len(order) - 1:
            return "broken"
        return "kept" if full else "waiting"
    b = rule["b"]
    both = a in at and b in at
    if kind == "before":
        if b in at and (a not in at or at[a] > at[b]):
            return "broken"
        return "kept" if both else "waiting"
    if kind == "apart":
        if both and at[b] == at[a] + 1:
            return "broken"
        return "kept" if both else "waiting"
    if kind == "then":
        if b in at and (a not in at or at[b] != at[a] + 1):
            return "broken"
        if a in at and at[a] + 1 < len(order) and order[at[a] + 1] != b:
            return "broken"
        return "kept" if both else "waiting"
    # within: b after a, at most k jobs later
    if b in at and (a not in at or not 0 < at[b] - at[a] <= rule["k"]):
        return "broken"
    if a in at and b not in at and len(order) - 1 - at[a] >= rule["k"]:
        return "broken"
    return "kept" if both else "waiting"


def broken(level, order):
    return [i for i, rule in enumerate(level["rules"]) if rule_state(level, order, rule) == "broken"]


def walks(level, order):
    stations = [level["steps"][i]["at"] for i in order]
    return sum(1 for x, y in zip(stations, stations[1:]) if x != y)


def sound(level, prefix=(), limit=10 ** 9):
    """Every whole sound order that starts with `prefix`, up to `limit` of them."""
    out = []
    if broken(level, list(prefix)):
        return out

    def go(order):
        if len(out) >= limit:
            return
        if len(order) == len(level["steps"]):
            out.append(order)
            return
        for i in range(len(level["steps"])):
            if i not in order and not broken(level, order + [i]):
                go(order + [i])

    go(list(prefix))
    return out


def start(level):
    return {"order": []}


def solved(level, work):
    return len(work["order"]) == len(level["steps"]) and not broken(level, work["order"])


def move(level, work, request):
    do, order = request.get("do"), list(work["order"])
    if do == "add":
        i = request.get("step")
        if type(i) is not int or not 0 <= i < len(level["steps"]) or i in order:
            return None, "That job cannot be added."
        order.append(i)
        cracks = broken(level, order)
        name = level["steps"][i]["name"]
        return {"order": order}, "%s is job %d.%s" % (name, len(order), " It cracks: %s" % rule_words(level, level["rules"][cracks[0]]) if cracks else "")
    if do == "remove":
        at = request.get("at")
        if type(at) is not int or not 0 <= at < len(order):
            return None, "There is no job in that place."
        step = order.pop(at)
        return {"order": order}, "%s is out of the line." % level["steps"][step]["name"]
    return None, "That is not something to do with the jobs."


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"order"} or not isinstance(data["order"], list):
        return None
    order = data["order"]
    if not all(type(i) is int and 0 <= i < len(level["steps"]) for i in order) or len(set(order)) != len(order):
        return None
    return {"order": list(order)}


def answer(level, work):
    return {"order": list(level["answer"])}


def score(level, work):
    return walks(level, work["order"])


def par(level):
    return walks(level, level["answer"])


def score_words(level, work):
    n = score(level, work)
    return "%d walk%s so far. The tidiest sound order makes %d." % (n, "" if n == 1 else "s", par(level))


def rule_words(level, rule):
    names = ["\u201c%s\u201d" % s["name"] for s in level["steps"]]
    a = names[rule["a"]]
    kind = rule["kind"]
    if kind == "first":
        text = "%s comes first" % a
    elif kind == "last":
        text = "%s comes last" % a
    elif kind == "before":
        text = "%s comes before %s" % (a, names[rule["b"]])
    elif kind == "apart":
        text = "Never %s straight after %s" % (names[rule["b"]], a)
    elif kind == "then":
        text = "%s comes straight after %s" % (names[rule["b"]], a)
    else:
        text = "%s comes after %s, no more than %d jobs later" % (names[rule["b"]], a, rule["k"])
    return "%s, %s." % (text, rule["why"])


def status(level, work):
    if solved(level, work):
        return "Sound work, with %d walks." % walks(level, work["order"])
    cracks = broken(level, work["order"])
    if cracks:
        return "%d rule%s broken. Take a job back out." % (len(cracks), "" if len(cracks) == 1 else "s")
    return "%d of %d jobs in line." % (len(work["order"]), len(level["steps"]))


def hint(level, work):
    order, names = work["order"], [s["name"] for s in level["steps"]]
    plan = "A sound order: %s." % ", ".join(names[i].lower() for i in level["answer"])
    nudge = "Start from the rules that tie two jobs together: find the jobs that can only come early, and the one that must end it."
    keep = len(order)
    while keep and not sound(level, order[:keep], 1):
        keep -= 1
    if keep < len(order):
        return {"nudge": nudge, "hint": "No sound order starts this way. Take out %s." % names[order[keep]].lower(), "answer": plan,
                "marks": {"at": keep}}
    ways = sound(level, order)
    best = min(ways, key=lambda way: walks(level, way))
    if len(order) == len(best):
        return {"nudge": nudge, "hint": "The line is sound.", "answer": plan, "marks": {}}
    return {"nudge": nudge, "hint": "Next, %s." % names[best[len(order)]].lower(), "answer": plan, "marks": {"step": best[len(order)]}}


def board(level, work, marks):
    order = work["order"]
    cracks = set(broken(level, order))
    steps = [{"name": s["name"], "at": s["at"], "used": i in order} for i, s in enumerate(level["steps"])]
    line = [{"step": i, "name": level["steps"][i]["name"], "at": level["steps"][i]["at"]} for i in order]
    checks = [{"words": rule_words(level, r), "state": "broken" if n in cracks else rule_state(level, order, r)} for n, r in enumerate(level["rules"])]
    return {"steps": steps, "line": line, "rules": checks, "walks": walks(level, order), "marks": marks}
