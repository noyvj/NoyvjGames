"""Calibration Bench: turn linked knobs until every needle sits on its mark. The rules module shared/workshop_core.py drives; no DOM, no clock, no luck.

A board is {"knobs": [position of each knob]}. The mechanics are in knobs.py."""

import knobs
import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "instrument", "instruments"
REWARD_TITLE, REWARD_TITLE_ONE = "Tuned instruments", "Reading true"
BEST_WORDS = "with the fewest clicks"

LABELS = {
    "first_solve": "First Reading", "five_solves": "Fine Fingers", "one_chapter": "A Full Panel", "half_way": "Half Calibrated",
    "all_solved": "Master Calibrator", "own_hands": "By Eye", "second_opinion": "Second Opinion", "best_one": "Not a Click Wasted",
    "best_ten": "Ten Clean Settings", "best_all": "Every Click Counted",
}
ABOUT = {
    "framing": "An instrument on the bench reads wrong. Its knobs are linked, so turning one moves several needles. Find the setting that puts each needle on its mark. The instruments are invented.",
    "how": [
        "Every gauge runs from 0 to 12. The triangle and the word show the mark it should read.",
        "Each knob says what one click up or down will do to the gauges before you press it.",
        "A click that would push a needle off the dial cannot be made, so sometimes another knob has to move first.",
        "A cam knob does something different at every click. Its next step is written on its buttons.",
        "Fewest clicks from the starting position is the best result.",
    ],
    "pledge": ["Nothing is timed.", "Nothing breaks: a needle simply stops at the pin.", "No luck: every instrument is searched in every position.",
               "Every instrument is open from the start."],
}
LETTERS = "KLMNP"


def start(level):
    return {"knobs": list(knobs.home(level))}


def solved(level, work):
    return knobs.matched(level, work["knobs"])


def score(level, work):
    return knobs.clicks(level, work["knobs"])


def par(level):
    return knobs.clicks(level, level["solution"])


def score_words(level, work):
    used = score(level, work)
    return "%d click%s from the start. The fewest that works is %d." % (used, "" if used == 1 else "s", par(level))


def move(level, work, request):
    i, by = request.get("knob"), request.get("by")
    if request.get("do") != "turn" or type(i) is not int or type(by) is not int or not 0 <= i < len(level["knobs"]) or by not in (1, -1):
        return None, "There is no such knob."
    after = knobs.turned(level, tuple(work["knobs"]), i, by)
    if after is None:
        end = not 0 <= work["knobs"][i] + by < len(level["knobs"][i]["table"])
        return None, "That knob is at its stop." if end else "A needle would hit the pin. Move another knob first."
    return {"knobs": list(after)}, "Knob %s %s." % (LETTERS[i], "up" if by > 0 else "down")


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"knobs"} or not isinstance(data["knobs"], list) or len(data["knobs"]) != len(level["knobs"]):
        return None
    if any(type(v) is not int or not 0 <= v < len(k["table"]) for v, k in zip(data["knobs"], level["knobs"])):
        return None
    if tuple(data["knobs"]) not in knobs.paths(level, knobs.home(level)):
        return None
    return {"knobs": list(data["knobs"])}


def answer(level, work):
    return {"knobs": list(level["solution"])}


def _clicks(steps):
    words = []
    for i, by in steps:
        name = "%s %s" % (LETTERS[i], "up" if by > 0 else "down")
        if words and words[-1][0] == name:
            words[-1][1] += 1
        else:
            words.append([name, 1])
    return ", ".join("%s %d" % (name, count) for name, count in words)


def hint(level, work):
    here, goal = tuple(work["knobs"]), tuple(level["solution"])
    whole = "From the start: %s." % _clicks(knobs.route(level, knobs.home(level), goal))
    if solved(level, work):
        return {"nudge": "Every needle is on its mark.", "hint": "Nothing more is needed.", "answer": whole, "marks": {}}
    now = knobs.reading(level, here)
    worst = max(range(len(now)), key=lambda g: abs(now[g] - level["target"][g]))
    step = knobs.route(level, here, goal)[0]
    return {"nudge": "%s is furthest off: it reads %d and wants %d." % (level["gauges"][worst], now[worst], level["target"][worst]),
            "hint": "Knob %s, one click %s, is a good next step." % (LETTERS[step[0]], "up" if step[1] > 0 else "down"), "answer": whole, "marks": {"turn": list(step)}}


def status(level, work):
    now = knobs.reading(level, work["knobs"])
    on = sum(1 for v, t in zip(now, level["target"]) if v == t)
    return "%d of %d needles on their marks." % (on, len(now))


def board(level, work, marks):
    here = tuple(work["knobs"])
    now = knobs.reading(level, here)
    gauges = [{"name": name, "value": v, "target": t} for name, v, t in zip(level["gauges"], now, level["target"])]
    dials = []
    for i, knob in enumerate(level["knobs"]):
        item = {"letter": LETTERS[i], "cam": knob["cam"], "turn": here[i] - knob["home"]}
        for key, by in (("up", 1), ("down", -1)):
            at = here[i] + by
            if 0 <= at < len(knob["table"]):
                delta = [b - a for a, b in zip(knob["table"][here[i]], knob["table"][at])]
                item[key] = {"effects": [[level["gauges"][g], d] for g, d in enumerate(delta) if d], "can": knobs.turned(level, here, i, by) is not None}
            else:
                item[key] = None
        dials.append(item)
    return {"gauges": gauges, "knobs": dials, "done": solved(level, work), "marks": marks}
