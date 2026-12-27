"""Dream Threads: join matching dream signs with threads that never cross. Rules module for shared/workshop_core.py; no DOM, no clock, no luck.

A board is {"threads": [[a, b, side], ...]} sorted, with a < b. The crossing rules and the search are threads.py."""

import levels
import threads

CHAPTERS = levels.CHAPTERS
THING, THINGS = "dream", "dreams"
REWARD_TITLE, REWARD_TITLE_ONE = "Quiet nights", "A quiet night"

LABELS = {
    "first_solve": "First Sleeper", "five_solves": "Night Sitter", "one_chapter": "A Week of Nights", "half_way": "Small Hours",
    "all_solved": "Everyone Sleeps", "own_hands": "Untangled Alone", "second_opinion": "Second Opinion", "every_chapter": "Every Kind of Night",
    "long_dream": "The Long Dream",
}
ABOUT = {
    "framing": "Some visitors cannot rest: their dreams are full of loose ends. Sit beside them and join each sign to its twin. The dreams are invented "
               "and mean nothing in particular.",
    "how": [
        "A dream is a line of signs. Join two of the same sign with a thread until every sign has one.",
        "Pick a side first: the waking side (left) or the deep side (right). Then tap a sign and its twin.",
        "Threads on the same side may not cross. Threads on opposite sides never touch each other.",
        "A knot is a dashed line on one side: no thread on that side may pass it. Some dreams also limit how many threads may lie one inside another.",
        "Tap a joined sign to move its thread to the side you have picked, or, if it is already there, to cut it.",
        "Keys: arrows move along the dream, S changes side, U undoes, C clears, N goes to the next dream, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed: the sleeper does not wake.", "Nothing is lost: undo, cutting and clear are free.",
               "No luck: every dream is proved to have a way to settle.", "Every dream is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _long(workshop):
    return sum(1 for i in workshop.solved_ids if len(workshop.by_id[i]["signs"]) >= 14)


EXTRA = [("every_chapter", "Settle a dream in every chapter.", 4, _visited), ("long_dream", "Settle 5 dreams of 14 signs or more.", 5, _long)]


def start(level):
    return {"threads": []}


def solved(level, work):
    return threads.settled(level, work["threads"])


def _at(work_threads, p):
    return next((i for i, t in enumerate(work_threads) if p in t[:2]), None)


def move(level, work, request):
    signs, do = level["signs"], request.get("do")
    held = [list(t) for t in work["threads"]]
    place = lambda p: type(p) is int and 0 <= p < len(signs)
    if do in ("cut", "flip"):
        at = request.get("at")
        i = _at(held, at) if place(at) else None
        if i is None:
            return None, "There is no thread there."
        if do == "cut":
            gone = held.pop(i)
            return {"threads": held}, "Cut the thread between places %d and %d." % (gone[0] + 1, gone[1] + 1)
        held[i][2] = 1 - held[i][2]
        side = held[i][2]
        text = "Moved to the %s." % threads.SIDES[side]
    elif do == "join":
        a, b, side = request.get("a"), request.get("b"), request.get("side")
        if not place(a) or not place(b) or a == b or type(side) is not int or side not in (0, 1):
            return None, "There is no such thread."
        if signs[a] != signs[b]:
            return None, "A %s only joins another %s." % (signs[a], signs[a])
        if _at(held, a) is not None or _at(held, b) is not None:
            return None, "One of those signs already has its thread."
        held.append([min(a, b), max(a, b), side])
        text = "Joined the two signs on the %s." % threads.SIDES[side]
    else:
        return None, "There is no such move."
    held.sort()
    why = threads.troubles(level, held)[1]
    return {"threads": held}, text + (" But %s." % why[0] if why else "")


def clean(level, data):
    signs = level["signs"]
    if not isinstance(data, dict) or set(data) != {"threads"} or not isinstance(data["threads"], list):
        return None
    used = []
    for t in data["threads"]:
        if not isinstance(t, list) or len(t) != 3 or any(type(v) is not int for v in t):
            return None
        a, b, side = t
        if not (0 <= a < b < len(signs)) or side not in (0, 1) or signs[a] != signs[b]:
            return None
        used += [a, b]
    if len(set(used)) != len(used):
        return None
    return {"threads": sorted(list(t) for t in data["threads"])}


def answer(level, work):
    return {"threads": [list(t) for t in level["answer"]]}


def status(level, work):
    if solved(level, work):
        return "Every sign has found its twin. The sleeper rests."
    why = threads.troubles(level, work["threads"])[1]
    text = "%d of %d threads." % (len(work["threads"]), len(level["signs"]) // 2)
    return text + (" %s." % (why[0][0].upper() + why[0][1:]) if why else "")


def _ways(level, p):
    signs = level["signs"]
    return sum(threads.fits(level, [], [min(p, q), max(p, q), side]) for q in range(len(signs)) if q != p and signs[q] == signs[p] for side in (0, 1))


def hint(level, work):
    signs, goal, held = level["signs"], level["answer"], work["threads"]
    p = min(range(len(signs)), key=lambda i: (_ways(level, i), i))
    n = _ways(level, p)
    nudge = "Look first at the %s in place %d: the knots leave it only %d way%s to be joined." % (signs[p], p + 1, n, "" if n == 1 else "s")
    pairs = [t[:2] for t in goal]
    wrong = [t for t in held if t[:2] not in pairs]     # every dream settles one way only, so such a thread has to go
    if wrong:
        a, b, side = wrong[0]
        words = "The thread between places %d and %d does not belong in the settled dream: cut it." % (a + 1, b + 1)
    else:
        a, b, side = ([t for t in goal if t not in held] or goal)[0]
        words = "In a settled dream, place %d joins place %d on the %s." % (a + 1, b + 1, threads.SIDES[side])
    lines = "; ".join("%d and %d on the %s" % (x + 1, y + 1, threads.SIDES[s]) for x, y, s in goal)
    return {"nudge": nudge, "hint": words,
            "answer": "Join places %s." % lines, "marks": {"a": a, "b": b, "side": side}}


def board(level, work, marks):
    held = work["threads"]
    bad = threads.troubles(level, held)[0]
    places = []
    for p, sign in enumerate(level["signs"]):
        i = _at(held, p)
        places.append({"sign": sign, "partner": None if i is None else sum(held[i][:2]) - p, "side": None if i is None else held[i][2]})
    return {"places": places, "threads": [{"a": a, "b": b, "side": s, "bad": i in bad} for i, (a, b, s) in enumerate(held)],
            "knots": level["knots"], "depth": level["depth"], "marks": marks}
