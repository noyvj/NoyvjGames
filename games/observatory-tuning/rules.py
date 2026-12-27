"""Two Needles: turn two coupled knobs until both needles of the old receiver are full. The rules module shared/workshop_core.py drives; no DOM, no
clock, no luck.

A board is {"dials": [left, right], "clicks": n}. The receiver's sums are radio.py."""

import levels
import radio

CHAPTERS = levels.CHAPTERS
THING, THINGS = "station", "stations"
REWARD_TITLE, REWARD_TITLE_ONE = "Station cards", "New station card"
BEST_WORDS = "within the careful count"
MAX_CLICKS = 999

LABELS = {
    "first_solve": "First Voice", "five_solves": "Five Frequencies", "one_chapter": "A Whole Band", "half_way": "Halfway up the Dial",
    "all_solved": "Every Station Heard", "own_hands": "By Ear Alone", "second_opinion": "Second Listener", "best_one": "Careful Fingers",
    "best_ten": "Light Touch", "best_all": "Never a Wasted Click", "every_chapter": "Every Band Tried", "two_chapters": "Two Clear Bands",
}
ABOUT = {
    "framing": "The tower's old receiver has two knobs and two needles. Somewhere on the dial a station is calling. Turn the knobs until both "
               "needles are full. The stations are invented.",
    "how": [
        "Press the minus and plus buttons to turn a knob one click. Each knob has 12 positions and goes round.",
        "Each needle has a setting made from the knobs: the card under the needles says how. It counts round a ring of 12.",
        "A needle shows 0 to 6 bars: the closer its setting is to the station, the more bars. Six is full. Faint stations show four lamps instead.",
        "Exactly one pair of knob positions fills both needles.",
        "The best result is reaching the station within the careful click count. A careful listener turns one knob once, watches both needles, and thinks.",
        "Keys: left and right arrows turn the left knob, down and up arrows turn the right knob, U undoes, C clears, N goes to the next station, H asks "
        "for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: the sums say exactly where the station is.",
               "Every station is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _full(workshop):
    return sum(1 for c in workshop.chapters if all(lv["id"] in workshop.solved_ids for lv in c["levels"]))


EXTRA = [("every_chapter", "Find a station in every band.", 4, _visited), ("two_chapters", "Find every station in two bands.", 2, _full)]


def start(level):
    return {"dials": list(level["start"]), "clicks": 0}


def solved(level, work):
    return work["dials"] == level["target"]


def move(level, work, request):
    knob, by = request.get("knob"), request.get("by")
    if request.get("do") != "turn" or knob not in (0, 1) or type(knob) is not int or by not in (1, -1) or type(by) is not int:
        return None, "There is no such move."
    if work["clicks"] >= MAX_CLICKS:
        return None, "The knob has clicked enough. Clear to start again."
    dials = list(work["dials"])
    dials[knob] = (dials[knob] + by) % radio.RING
    return {"dials": dials, "clicks": work["clicks"] + 1}, "The %s knob is at %d." % (radio.KNOBS[knob], dials[knob])


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"dials", "clicks"}:
        return None
    dials, clicks = data["dials"], data["clicks"]
    if not isinstance(dials, list) or len(dials) != 2 or not all(type(v) is int and 0 <= v < radio.RING for v in dials):
        return None
    if type(clicks) is not int or not 0 <= clicks <= MAX_CLICKS:
        return None
    return {"dials": list(dials), "clicks": clicks}


def score(level, work):
    return work["clicks"]


def par(level):
    return level["par"]


def score_words(level, work):
    return "%d clicks so far. The careful count here is %d." % (work["clicks"], level["par"])


def answer(level, work):
    return {"dials": list(level["target"]), "clicks": min(MAX_CLICKS, work["clicks"] + radio.shortest(level, work["dials"]))}


def _way(from_, to):
    up = (to - from_) % radio.RING
    return ("up %d" % up, 1) if up <= radio.RING - up else ("down %d" % (radio.RING - up), -1)


def hint(level, work):
    dials, target = work["dials"], level["target"]
    knob = 0 if dials[0] != target[0] else 1
    text, step = _way(dials[knob], target[knob])
    nudge = "Turn the %s knob one click and watch which needles move, and which way." % radio.KNOBS[knob]
    return {"nudge": nudge, "hint": "The %s knob wants to go %s." % (radio.KNOBS[knob], text if text != "up 0" else "nowhere"),
            "answer": "Set the left knob to %d and the right knob to %d." % (target[0], target[1]), "marks": {"knob": knob, "by": step}}


def status(level, work):
    if solved(level, work):
        return "Both needles are full. The station comes through."
    got = radio.bars(level, work["dials"])
    if level["faint"]:
        return "Carrier %d of 4 lamps, clarity %d of 4." % (radio.lamps(got[0]), radio.lamps(got[1]))
    return "Carrier %d of 6 bars, clarity %d of 6." % (got[0], got[1])


def board(level, work, marks):
    got = radio.bars(level, work["dials"])
    now = radio.settings(level["mix"], work["dials"])
    needles = [{"name": radio.NEEDLES[i], "setting": now[i], "show": radio.lamps(got[i]) if level["faint"] else got[i],
                "full": 4 if level["faint"] else radio.FULL, "mix": "%s follows %s." % (radio.NEEDLES[i], radio.words_for(level["mix"][i]))}
               for i in range(2)]
    return {"dials": list(work["dials"]), "needles": needles, "faint": level["faint"], "clicks": work["clicks"], "par": level["par"],
            "solved": solved(level, work), "marks": marks}
