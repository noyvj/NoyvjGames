"""Seed Trays: sow each packet in the one bed that suits it, reading light, soil, season and neighbour clues. The rules module
shared/workshop_core.py drives; no DOM, no clock, no luck.

A board is {"at": [bed number, or null while in the box, for each packet]}. The clues and the solver are trays.py."""

import levels
import trays

CHAPTERS = levels.CHAPTERS
THING, THINGS = "tray", "trays"
REWARD_TITLE, REWARD_TITLE_ONE = "Seedlings", "Shoots up"

LABELS = {
    "first_solve": "First Shoot", "five_solves": "Seed Sorter", "one_chapter": "A Whole Shelf", "half_way": "Halfway Through Spring",
    "all_solved": "Every Seed at Home", "own_hands": "Your Own Green Thumb", "second_opinion": "Second Opinion",
    "every_shelf": "A Bit of Everything", "full_houses": "Eight at a Time",
}
ABOUT = {
    "framing": "A box of seed packets and a row of beds. Each packet knows what it likes, and some are fussy about neighbours. The farm is invented.",
    "how": [
        "Tap a packet, then tap a bed to sow it. Tap a sown bed with no packet chosen to take it back.",
        "A packet's card lists what it needs: light, soil and season. A need it does not list can be anything.",
        "The clues speak about where packets sit: side by side, in the same row, further left, or in an end bed.",
        "There is exactly one way that meets every need and every clue.",
        "Keys: arrows move between beds, Enter acts, 1 to 8 pick a packet, U undoes, C clears, N next, H suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is wasted: a packet can always be taken back.", "No guessing needed: every tray has one checked answer.",
               "Every tray is open from the start."],
}


def _chapter_counts(workshop):
    return [sum(1 for level in c["levels"] if level["id"] in workshop.solved_ids) for c in workshop.chapters]


EXTRA = [
    ("every_shelf", "Solve a tray from every chapter.", 4, lambda w: sum(1 for n in _chapter_counts(w) if n)),
    ("full_houses", "Solve 3 eight-bed trays.", 3, lambda w: _chapter_counts(w)[-1]),
]


def start(level):
    return {"at": [None] * len(level["seeds"])}


def solved(level, work):
    at = work["at"]
    return (all(bed is not None and trays.fits(level, seed, bed) for seed, bed in enumerate(at))
            and all(trays.holds(level, clue, at) for clue in level["clues"]))


def move(level, work, request):
    what, bed = request.get("do"), request.get("bed")
    if what not in ("sow", "lift") or type(bed) is not int or not 0 <= bed < len(level["beds"]):
        return None, "There is no such move."
    at = list(work["at"])
    if what == "lift":
        if bed not in at:
            return None, "That bed is empty."
        seed = at.index(bed)
        at[seed] = None
        return {"at": at}, "%s goes back in the box." % level["seeds"][seed]["name"]
    seed = request.get("seed")
    if type(seed) is not int or not 0 <= seed < len(at):
        return None, "There is no such packet."
    if at[seed] == bed:
        return None, "%s is there already." % level["seeds"][seed]["name"]
    if bed in at:
        at[at.index(bed)] = None
    at[seed] = bed
    return {"at": at}, "Sown: %s." % level["seeds"][seed]["name"]


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"at"} or not isinstance(data["at"], list) or len(data["at"]) != len(level["seeds"]):
        return None
    if not all(v is None or (type(v) is int and 0 <= v < len(level["beds"])) for v in data["at"]):
        return None
    used = [v for v in data["at"] if v is not None]
    return {"at": list(data["at"])} if len(used) == len(set(used)) else None


def answer(level, work):
    return {"at": list(level["solution"])}


def _bed_words(level, bed):
    row, col = trays.place(level, bed)
    return "row %d, column %d" % (row + 1, col + 1)


def hint(level, work):
    at, good = work["at"], level["solution"]
    seeds = level["seeds"]
    whole = "The sowing: %s." % "; ".join("%s at %s" % (seeds[s]["name"], _bed_words(level, b)) for s, b in enumerate(good))
    wrong = [s for s, bed in enumerate(at) if bed is not None and bed != good[s]]
    if wrong:
        seed = wrong[0]
        return {"nudge": "One packet is in a bed it cannot keep.", "hint": "Take %s back out of %s." % (seeds[seed]["name"], _bed_words(level, at[seed])),
                "answer": whole, "marks": {"beds": [at[seed]]}}
    waiting = [s for s, bed in enumerate(at) if bed is None]
    if not waiting:
        return {"nudge": "Every packet is sown.", "hint": "Nothing more is needed.", "answer": whole, "marks": {}}
    seed = min(waiting, key=lambda s: (sum(1 for b in range(len(level["beds"])) if trays.fits(level, s, b) and b not in at), s))
    return {"nudge": "Think about %s next: few beds suit it." % seeds[seed]["name"],
            "hint": "%s goes at %s." % (seeds[seed]["name"], _bed_words(level, good[seed])), "answer": whole, "marks": {"beds": [good[seed]]}}


def _unmet(level, work):
    at = work["at"]
    bad = sum(1 for s, bed in enumerate(at) if bed is not None and not trays.fits(level, s, bed))
    return bad + sum(1 for clue in level["clues"] if trays.holds(level, clue, at) is False)


def status(level, work):
    if solved(level, work):
        return "Every packet is where it wants to be."
    sown = sum(1 for bed in work["at"] if bed is not None)
    unmet = _unmet(level, work)
    words = "%d of %d packets sown." % (sown, len(work["at"]))
    return words + (" %d need%s or clue%s not met." % (unmet, "" if unmet == 1 else "s", "" if unmet == 1 else "s") if unmet else "")


def board(level, work, marks):
    at = work["at"]
    beds = []
    for i, bed in enumerate(level["beds"]):
        seed = at.index(i) if i in at else -1
        beds.append(dict(bed, seed=seed, name=level["seeds"][seed]["name"] if seed >= 0 else "",
                         unhappy=[k for k, v in level["seeds"][seed]["wants"].items() if bed[k] != v] if seed >= 0 else []))
    seeds = [{"name": s["name"], "wants": s["wants"], "bed": at[i]} for i, s in enumerate(level["seeds"])]
    clues = [{"text": trays.words(level, clue), "state": {True: "met", False: "not met", None: "waiting"}[trays.holds(level, clue, at)]}
             for clue in level["clues"]]
    return {"cols": level["cols"], "rows": len(beds) // level["cols"], "beds": beds, "seeds": seeds, "clues": clues, "done": solved(level, work), "marks": marks}
