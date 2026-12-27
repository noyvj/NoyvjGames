"""Sharpening: find a blade's true angle by the sparks, with no timer. The rules module shared/workshop_core.py drives; no DOM, no clock, no luck.

A board is {"dial": [value...], "touches": [[value...], ...]}. The whetstone and the solver are stone.py."""

import levels
import stone

CHAPTERS = levels.CHAPTERS
THING, THINGS = "blade", "blades"
REWARD_TITLE, REWARD_TITLE_ONE = "Sharpened tools", "Sharp tool"
BEST_WORDS = "within the keeper's count of touches"
STRENGTH = ["a dull scrape, hardly a spark", "a few short red sparks", "a spray of orange sparks", "a steady yellow fan", "a long bright fan",
            "a full white fan: true"]
KEPT = 30

LABELS = {
    "first_solve": "First Edge", "five_solves": "Steady Wrist", "one_chapter": "A Whole Rack", "half_way": "Halfway round the Wheel",
    "all_solved": "Master Sharpener", "own_hands": "By Feel", "second_opinion": "Second Opinion", "best_one": "Light on the Stone",
    "best_ten": "Ten Clean Edges", "best_all": "Never Over-ground",
}
ABOUT = {
    "framing": "The woodcutter's tools are blunt. Each blade has one true angle: set the dial, touch it to the stone and read the sparks until the "
               "fan turns white. The woodcutter and the tools are invented; this is a puzzle, not sharpening advice.",
    "how": [
        "Set the angle, then touch the blade to the stone. The sparks are stronger the nearer you are.",
        "On the first blades the fan also leans: it tells whether you are too steep or too shallow.",
        "Some blades have two dials. Each may have its own sparks, or both may share one fan.",
        "Every blade can be found within its count of touches, without any guessing luck.",
        "Keys: [ and ] turn the first dial, T touches the stone, U undoes, C clears, N goes to the next blade, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: a blade is never ground away, and clear starts it afresh.",
               "No luck: a solver finds every possible angle within the count.", "Every blade is open from the start."],
}


def start(level):
    return {"dial": list(level["start"]), "touches": []}


def solved(level, work):
    return bool(work["touches"]) and work["touches"][-1] == level["target"]


def score(level, work):
    return len(work["touches"])


def par(level):
    return level["par"]


def score_words(level, work):
    n = len(work["touches"])
    return "%d touch%s made; the keeper manages any such blade within %d." % (n, "" if n == 1 else "es", level["par"])


def move(level, work, request):
    what = request.get("do")
    dials = level["dials"]
    if what == "dial":
        i, value = request.get("dial"), request.get("value")
        if type(i) is not int or not 0 <= i < len(dials) or type(value) is not int or not dials[i][1] <= value <= dials[i][2]:
            return None, "The dial does not go there."
        if work["dial"][i] == value:
            return None, "The dial is already there."
        dial = list(work["dial"])
        dial[i] = value
        return {"dial": dial, "touches": [list(t) for t in work["touches"]]}, "%s set to %d°." % (dials[i][0], value)
    if what == "touch":
        if work["touches"] and work["touches"][-1] == work["dial"]:
            return None, "You have just touched at that setting. Turn the dial first."
        if len(work["touches"]) >= KEPT:
            return None, "The stone is full of old marks. Clear the blade to start again."
        new = {"dial": list(work["dial"]), "touches": [list(t) for t in work["touches"]] + [list(work["dial"])]}
        return new, "Sparks: %s." % _words(level, stone.read(level, work["dial"], level["target"]))
    return None, "There is no such move."


def _setting(level, value):
    return (isinstance(value, list) and len(value) == len(level["dials"])
            and all(type(v) is int and d[1] <= v <= d[2] for v, d in zip(value, level["dials"])))


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"dial", "touches"} or not _setting(level, data["dial"]):
        return None
    touches = data["touches"]
    if not isinstance(touches, list) or len(touches) > KEPT or not all(_setting(level, t) for t in touches):
        return None
    return {"dial": list(data["dial"]), "touches": [list(t) for t in touches]}


def answer(level, work):
    made = [list(t) for t in work["touches"]]
    if not solved(level, work):
        made += stone.finish(level, made, level["target"])
    if len(made) > KEPT:
        made = stone.finish(level, [], level["target"])
    return {"dial": list(level["target"]), "touches": made}


def _names(level):
    return ["Sparks"] if level["joint"] or len(level["dials"]) == 1 else [d[0] for d in level["dials"]]


def _words(level, reading):
    out = []
    for name, (band, lean) in zip(_names(level), reading):
        line = STRENGTH[band]
        if lean:
            line += ", leaning " + ("to the steep side" if lean > 0 else "to the shallow side")
        out.append(line if len(reading) == 1 else "%s: %s" % (name.lower(), line))
    return "; ".join(out)


def _setting_words(level, setting):
    return " and ".join("%s %d°" % (d[0].lower(), v) for d, v in zip(level["dials"], setting))


def hint(level, work):
    left = stone.fitting(level, work["touches"], level["target"])
    spans = []
    for i, d in enumerate(level["dials"]):
        values = sorted({c[i] for c in left})
        spans.append("%s is %s" % (d[0].lower(), "%d°" % values[0] if len(values) == 1 else "somewhere from %d° to %d°" % (values[0], values[-1])))
    rest = [] if solved(level, work) else stone.finish(level, work["touches"], level["target"])
    nxt = rest[0] if rest else level["target"]
    return {"nudge": "From your touches so far, the %s." % ", and the ".join(spans),
            "hint": "Try %s." % _setting_words(level, nxt),
            "answer": "Touch at: %s." % "; then ".join(_setting_words(level, t) for t in rest),
            "marks": {"dial": list(nxt)}}


def status(level, work):
    if solved(level, work):
        return "The edge is true: %s." % _setting_words(level, level["target"])
    if not work["touches"]:
        return "Set the dial and touch the stone."
    return "Last touch: %s." % _words(level, stone.read(level, work["touches"][-1], level["target"]))


def board(level, work, marks):
    dials = [{"name": d[0], "low": d[1], "high": d[2], "value": v} for d, v in zip(level["dials"], work["dial"])]
    gauges = []
    if work["touches"]:
        reading = stone.read(level, work["touches"][-1], level["target"])
        gauges = [{"name": n, "band": b, "lean": lean, "words": STRENGTH[b]} for n, (b, lean) in zip(_names(level), reading)]
    history = [{"setting": _setting_words(level, t), "words": _words(level, stone.read(level, t, level["target"]))} for t in work["touches"]]
    return {"dials": dials, "gauges": gauges, "history": history, "lean": level["lean"], "joint": level["joint"], "marks": marks}
