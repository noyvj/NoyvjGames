"""The Long Table: seat the guests so every house rule holds and as many wishes as can be are granted. Rules module for shared/workshop_core.py; no DOM,
no clock, no luck. Every guest is made up.

A board is {"seats": [guest index or null, one per seat]}. The table logic is seats.py."""

import levels
import seats

CHAPTERS = levels.CHAPTERS
THING, THINGS = "table", "tables"
REWARD_TITLE, REWARD_TITLE_ONE = "Merry suppers", "New merry supper"
BEST_WORDS = "with the happiest seating"

LABELS = {
    "first_solve": "First Supper", "five_solves": "Good Host", "one_chapter": "A Full Week", "half_way": "Well Known Here",
    "all_solved": "Keeper of the Long Table", "own_hands": "Reads a Room", "second_opinion": "Second Opinion",
    "best_one": "Not One Sour Face", "best_ten": "Warm Room", "best_all": "The Happiest House",
    "every_chapter": "Every Night Served", "two_chapters": "Two Weeks Seated",
}
ABOUT = {
    "framing": "Supper at the Lantern and Loaf is one long table, and Hedda the keeper has her rules. Some guests are old friends, some are not speaking, "
               "and all of them have wishes. Everyone here is invented.",
    "how": [
        "Tap a guest, then tap a seat. Tap a taken seat with no guest chosen to lift that guest.",
        "Rules must all hold. Wishes are extra: the supper is served when the rules hold, and it is best when the most wishes are granted.",
        "Beside means the next seat on the same side (or a head next to an end seat). Opposite means straight across the table.",
        "The hearth is at the left end and the door at the right end. The window side is the top row.",
        "A mark beside each line shows whether it is kept, broken, or still open.",
        "Keys: arrows move between seats, U undoes, C clears, N goes to the next table, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every table is proved solvable, and its happiest seating too.",
               "Every table is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _full_chapters(workshop):
    return sum(1 for c in workshop.chapters if all(lv["id"] in workshop.solved_ids for lv in c["levels"]))


EXTRA = [("every_chapter", "Seat a table in every chapter.", 4, _visited), ("two_chapters", "Finish every table in two chapters.", 2, _full_chapters)]


def start(level):
    return {"seats": [None] * seats.seat_count(level)}


def solved(level, work):
    seating = work["seats"]
    return None not in seating and all(seats.holds(level, seating, c) for c in level["musts"])


def score(level, work):
    return seats.unmet(level, work["seats"], level["wishes"])


def par(level):
    return level["par"]


def score_words(level, work):
    total = len(level["wishes"])
    granted = total - seats.unmet(level, work["seats"], level["wishes"])
    line = "%d of %d wishes granted; the happiest seating grants %d." % (granted, total, total - level["par"])
    if solved(level, work) and granted < total - level["par"]:
        line += " The supper is served; swap guests to make it happier."
    return line


def move(level, work, request):
    count = seats.seat_count(level)
    seating, do = list(work["seats"]), request.get("do")
    guest, seat = request.get("guest"), request.get("seat")
    if type(seat) is not int or not 0 <= seat < count:
        return None, "There is no such seat."
    if do == "lift":
        if seating[seat] is None:
            return None, "That seat is empty."
        name = level["guests"][seating[seat]]["name"]
        seating[seat] = None
        return {"seats": seating}, "%s stands up." % name
    if do != "put":
        return None, "There is no such move."
    if type(guest) is not int or not 0 <= guest < count:
        return None, "There is no such guest."
    if seating[seat] == guest:
        return None, "That guest already sits there."
    if guest in seating:
        seating[seating.index(guest)] = seating[seat]
    seating[seat] = guest
    return {"seats": seating}, "%s takes %s." % (level["guests"][guest]["name"], seats.seat_name(level, seat))


def clean(level, data):
    count = seats.seat_count(level)
    if not isinstance(data, dict) or set(data) != {"seats"} or not isinstance(data["seats"], list) or len(data["seats"]) != count:
        return None
    seating = data["seats"]
    if not all(v is None or (type(v) is int and 0 <= v < count) for v in seating):
        return None
    used = [v for v in seating if v is not None]
    return {"seats": list(seating)} if len(used) == len(set(used)) else None


def answer(level, work):
    return {"seats": list(level["home"])}


def status(level, work):
    seating = work["seats"]
    if solved(level, work):
        return "Every rule holds. Supper is served."
    broken = sum(seats.holds(level, seating, c) is False for c in level["musts"])
    return "%d of %d guests seated. %s" % (sum(v is not None for v in seating), len(seating),
                                           "No rule is broken." if not broken else "%d rule%s broken." % (broken, " is" if broken == 1 else "s are"))


def hint(level, work):
    goal, seating = level["home"], work["seats"]
    broken = [c for c in level["musts"] if seats.holds(level, seating, c) is False]
    wrong = [i for i in range(len(goal)) if seating[i] != goal[i]]
    counts = [sum(g in c[1:] for c in level["musts"]) for g in range(len(goal))]
    if broken:
        nudge = "Look at this rule again: %s" % seats.words(level, broken[0])
    else:
        busiest = max(range(len(goal)), key=lambda g: counts[g])
        nudge = "Start with %s, who has the most rules to their name." % level["guests"][busiest]["name"]
    at = max(wrong or [0], key=lambda i: counts[goal[i]])
    spot = "%s sits on %s." % (level["guests"][goal[at]]["name"], seats.seat_name(level, at))
    full = "; ".join("%s: %s" % (level["guests"][g]["name"], seats.seat_name(level, i)) for i, g in enumerate(goal))
    return {"nudge": nudge, "hint": spot.replace("sits on the head", "sits at the head"), "answer": "One of the happiest seatings. %s." % full,
            "marks": {"seat": at, "guest": goal[at]}}


def board(level, work, marks):
    seating = work["seats"]
    states = {True: "kept", False: "broken", None: "open"}
    lines = [{"words": seats.words(level, c), "state": states[seats.holds(level, seating, c)], "must": must}
             for must, group in ((True, level["musts"]), (False, level["wishes"])) for c in group]
    return {"per_side": level["per_side"], "heads": bool(level.get("heads")), "guests": [dict(g) for g in level["guests"]],
            "seats": list(seating), "names": [seats.seat_name(level, i) for i in range(len(seating))], "lines": lines, "marks": marks}
