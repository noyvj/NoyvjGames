"""Cut List: cut the ordered planks from the logs in the yard and fell as little timber as possible. Rules module for
shared/workshop_core.py; no DOM, no clock, no luck.

A board is {"cuts": [[plank lengths] per segment]}; segments are numbered along the whole yard (packing.segments)."""

import levels
import packing

CHAPTERS = levels.CHAPTERS
THING, THINGS = "slip", "slips"
REWARD_TITLE, REWARD_TITLE_ONE = "Orders filled", "New timber order filled"
BEST_WORDS = "with the least waste"

LABELS = {
    "first_solve": "First Plank", "five_solves": "Good Sawyer", "one_chapter": "A Full Cart", "half_way": "Halfway through the Yard",
    "all_solved": "Yard Master", "own_hands": "Measured by Eye", "second_opinion": "Second Opinion", "best_one": "Nothing to Burn",
    "best_ten": "Thrifty", "best_all": "Not a Splinter Wasted", "saw_bite": "Mind the Saw", "knotted": "Round the Knot",
}
EXTRA = (
    ("saw_bite", "Solve a slip where the saw takes a bite.", 1, lambda w: sum(1 for i in w.solved_ids if w.by_id[i]["kerf"])),
    ("knotted", "Solve a slip with a knotted log in the yard.", 1,
     lambda w: sum(1 for i in w.solved_ids if any(len(log) > 1 for log in w.by_id[i]["yard"]))),
)
ABOUT = {
    "framing": "The builder hands you an order slip and points at the yard. Every log you touch has to be felled and hauled, so the fewer "
               "and shorter the better. The yard and the orders are invented.",
    "how": [
        "Choose a plank size on the slip, then press Cut here on a log with room for it.",
        "Press a cut plank to glue the problem back together: it returns to the slip.",
        "Cut every plank on the slip to solve it. The whole of every log you cut into is counted as felled.",
        "In later chapters the saw itself eats one length between two planks, and a knot splits a log in two.",
        "Keys: number keys 2 to 9 choose that plank size, U undoes, C clears, N goes to the next slip, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is used up for good: undo, return and clear are free.",
               "No luck: every slip is proved possible, and the least waste is worked out by trying every way.", "Every slip is open from the start."],
}

_PAR = {}


def cheapest(level):
    if level["id"] not in _PAR:
        _PAR[level["id"]] = packing.best(level)
    return _PAR[level["id"]]


def start(level):
    return {"cuts": [[] for _ in packing.segments(level)]}


def solved(level, work):
    return packing.remaining(level, work["cuts"]) == [] and packing.fits(level, work["cuts"])


def _log_number(level, slot):
    return packing.segments(level)[slot][0] + 1


def move(level, work, request):
    what, size, slot = request.get("do"), request.get("size"), request.get("slot")
    cuts = [list(c) for c in work["cuts"]]
    if type(size) is not int or type(slot) is not int or not 0 <= slot < len(cuts):
        return None, "There is no such cut."
    if what == "return":
        if size not in cuts[slot]:
            return None, "No plank of that size was cut there."
        cuts[slot].remove(size)
        return {"cuts": cuts}, "The %d plank goes back on the slip." % size
    if what != "cut":
        return None, "There is no such move."
    if size not in packing.remaining(level, cuts):
        return None, "The slip asks for no more planks %d long." % size
    cuts[slot] = sorted(cuts[slot] + [size], reverse=True)
    if not packing.fits(level, cuts):
        return None, "There is not room for a %d there." % size
    return {"cuts": cuts}, "Cut a %d from log %d." % (size, _log_number(level, slot))


def clean(level, data):
    cuts = data.get("cuts") if isinstance(data, dict) else None
    if not isinstance(cuts, list) or len(cuts) != len(packing.segments(level)):
        return None
    if not all(isinstance(c, list) and all(type(p) is int and p > 0 for p in c) for c in cuts):
        return None
    out = {"cuts": [sorted(c, reverse=True) for c in cuts]}
    if packing.remaining(level, out["cuts"]) is None or not packing.fits(level, out["cuts"]):
        return None
    return out


def score(level, work):
    return packing.felled(level, work["cuts"])


def par(level):
    return cheapest(level)[0]


def score_words(level, work):
    return "Timber felled so far: %d. The least this slip can be done with: %d." % (score(level, work), par(level))


def status(level, work):
    left = packing.remaining(level, work["cuts"])
    if not left:
        return "Every plank on the slip is cut."
    return "%d of %d planks still to cut." % (len(left), len(level["order"]))


def answer(level, work):
    return {"cuts": [sorted(c, reverse=True) for c in cheapest(level)[1]]}


def _finish(level, cuts):
    """A least-waste way to finish from these cuts, or None."""
    found = packing.best(level, cuts)
    return found[1] if found and found[0] <= par(level) else None


def hint(level, work):
    cuts = work["cuts"]
    slots = packing.segments(level)
    words = "Least-waste cutting: " + "; ".join("log %d takes %s" % (slots[s][0] + 1, " + ".join(str(p) for p in pieces))
                                               for s, pieces in enumerate(cheapest(level)[1]) if pieces) + "."
    done = _finish(level, cuts)
    if done is not None:
        size = packing.remaining(level, cuts)[0]
        slot = next(s for s in range(len(cuts)) if done[s].count(size) > cuts[s].count(size))
        return {"nudge": "Find a home for the %d plank before the shorter ones." % size,
                "hint": "Cut the %d from log %d, marked with dashes." % (size, _log_number(level, slot)),
                "answer": words, "marks": {"slot": slot, "size": size}}
    for slot, pieces in enumerate(cuts):
        for size in sorted(set(pieces)):
            trial = [list(c) for c in cuts]
            trial[slot].remove(size)
            if _finish(level, trial) is not None:
                return {"nudge": "One cut you have made will cost extra timber.",
                        "hint": "Return the %d plank cut from log %d." % (size, _log_number(level, slot)),
                        "answer": words, "marks": {"slot": slot, "size": size}}
    return {"nudge": "A few of these cuts will cost extra timber.", "hint": "Clear the yard and place the longest plank first.",
            "answer": words, "marks": {}}


def board(level, work, marks):
    cuts, kerf = work["cuts"], level["kerf"]
    left = packing.remaining(level, cuts)
    logs, slot = [], 0
    for number, log in enumerate(level["yard"], 1):
        parts = []
        for length in log:
            pieces = cuts[slot]
            free = length - packing.used_length(pieces, kerf) - (kerf if pieces else 0)
            parts.append({"slot": slot, "length": length, "pieces": pieces, "room": max(0, free)})
            slot += 1
        logs.append({"number": number, "total": sum(log), "knot": len(log) > 1, "segments": parts})
    slip = [{"size": size, "total": level["order"].count(size), "left": left.count(size)} for size in sorted(set(level["order"]), reverse=True)]
    return {"logs": logs, "slip": slip, "kerf": kerf, "longest": max(sum(log) for log in level["yard"]), "marks": marks}
