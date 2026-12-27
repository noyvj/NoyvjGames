"""Gear Train: choose, order and flip wheels so the output turns at the right speed and the right way. The rules module shared/workshop_core.py drives;
no DOM, no clock, no luck.

A board is {"train": [[wheel number, flipped 0 or 1], ...]} from the driver to the output. The mechanics are in train.py."""

from fractions import Fraction

import levels
import train as gears

CHAPTERS = levels.CHAPTERS
THING, THINGS = "drive", "drives"
REWARD_TITLE, REWARD_TITLE_ONE = "Drive units", "Turning true"
BEST_WORDS = "with the fewest wheels"

LABELS = {
    "first_solve": "First Mesh", "five_solves": "Wheel Hand", "one_chapter": "A Full Rack", "half_way": "Half Geared",
    "all_solved": "Master of Trains", "own_hands": "By Eye", "second_opinion": "Second Opinion", "best_one": "No Spare Wheel",
    "best_ten": "Ten Tidy Trains", "best_all": "Every Tooth Counted",
}
ABOUT = {
    "framing": "A drive needs to turn at a certain speed and in a certain direction. Choose wheels from the drawer and line them up between the driver and the output. The bench is invented.",
    "how": [
        "The driver turns the first wheel, each wheel turns the next, and the last one turns the output.",
        "Every mesh turns the direction round, so an odd number of wheels makes the output turn the same way as the driver.",
        "A mesh changes speed by teeth: a wheel with 24 teeth turning one with 8 makes it go 3 times as fast.",
        "A single wheel is an idler: it turns the direction round without changing speed. A double wheel's two faces turn together and can be flipped.",
        "In later chapters fine (f) teeth mesh only with fine, coarse (c) only with coarse, and the frame has a limited number of teeth.",
        "Tap a wheel in the drawer to add it next to the output. Tap Take out to remove it.",
    ],
    "pledge": ["Nothing is timed.", "Nothing breaks: a train that does not fit simply does not turn.", "No luck: every drive is checked by trying every train.",
               "Every drive is open from the start."],
}


def _pack(train):
    return {"train": [[i, f] for i, f in train]}


def start(level):
    return {"train": []}


def solved(level, work):
    return gears.works(level, work["train"])


def score(level, work):
    return len(work["train"])


def par(level):
    return len(level["solution"])


def score_words(level, work):
    return "%d wheel%s in the train. The fewest that works is %d." % (len(work["train"]), "" if len(work["train"]) == 1 else "s", par(level))


def _letter(i):
    return gears.LETTERS[i]


def move(level, work, request):
    do, train = request.get("do"), [list(item) for item in work["train"]]
    if do == "add":
        i = request.get("wheel")
        if type(i) is not int or not 0 <= i < len(level["wheels"]):
            return None, "There is no such wheel."
        if any(item[0] == i for item in train):
            return None, "That wheel is already in the train."
        if len(train) >= level["axles"]:
            return None, "All %d axles are in use. Take a wheel out first." % level["axles"]
        train.append([i, 0])
        return _pack(train), "Wheel %s added." % _letter(i)
    at = request.get("at")
    if do not in ("remove", "flip") or type(at) is not int or not 0 <= at < len(train):
        return None, "There is no such move."
    if do == "remove":
        return _pack(train[:at] + train[at + 1:]), "Wheel %s taken out." % _letter(train.pop(at)[0])
    if len(level["wheels"][train[at][0]]["teeth"]) < 2:
        return None, "A single wheel looks the same both ways."
    train[at][1] = 1 - train[at][1]
    return _pack(train), "Wheel %s flipped." % _letter(train[at][0])


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"train"} or not isinstance(data["train"], list) or len(data["train"]) > level["axles"]:
        return None
    seen, train = set(), []
    for item in data["train"]:
        if not isinstance(item, list) or len(item) != 2 or not all(type(v) is int for v in item):
            return None
        i, f = item
        if not 0 <= i < len(level["wheels"]) or i in seen or f not in (0, 1) or (f and len(level["wheels"][i]["teeth"]) < 2):
            return None
        seen.add(i)
        train.append([i, f])
    return _pack(train)


def answer(level, work):
    return _pack(level["solution"])


def _speed(value):
    value = Fraction(value)
    return str(value.numerator) if value.denominator == 1 else "%d/%d" % (value.numerator, value.denominator)


def _turns(value):
    return "%s turn%s" % (_speed(value), "" if Fraction(value) == 1 else "s")


def _describe(level, item):
    wheel = level["wheels"][item[0]]
    if len(wheel["teeth"]) == 1:
        return "%s (%d teeth)" % (_letter(item[0]), wheel["teeth"][0])
    near, far = gears.faces(level, item)
    return "%s (%d meshes first, %d drives on)" % (_letter(item[0]), near[0], far[0])


def hint(level, work):
    plan, train = level["solution"], work["train"]
    whole = "A shortest train, from the driver: " + ", then ".join(_describe(level, item) for item in plan) + "." if plan else "No wheels are needed."
    if solved(level, work):
        return {"nudge": "The output turns as asked.", "hint": "Nothing more is needed.", "answer": whole, "marks": {}}
    same = 0
    while same < min(len(train), len(plan)) and train[same] == plan[same]:
        same += 1
    if not gears.fits(level, train):
        nudge = "Two faces in the train have different pitches, so they cannot mesh."
    else:
        nudge = "The output makes %s for each turn of the driver, the %s way. It should make %s, the %s way." % (
            _turns(gears.ratio(level, train)), "same" if gears.same_way(train) else "other", _turns(Fraction(*level["target"])), "same" if level["same"] else "other")
    if same < len(train):
        words = "In one shortest train, the wheel in place %d is different. Take it out." % (same + 1)
        marks = {"at": [same]}
    else:
        words = "In one shortest train, the next wheel is %s." % _describe(level, plan[same])
        marks = {"wheels": [plan[same][0]]}
    return {"nudge": nudge, "hint": words, "answer": whole, "marks": marks}


def status(level, work):
    train = work["train"]
    if not gears.fits(level, train):
        return "Stuck: two faces with different pitches meet, so nothing turns."
    line = "The output makes %s for each turn of the driver, the %s way." % (_turns(gears.ratio(level, train)), "same" if gears.same_way(train) else "other")
    if level["budget"] and gears.teeth_used(level, train) > level["budget"]:
        line += " The frame has no room: %d of %d teeth." % (gears.teeth_used(level, train), level["budget"])
    return line


def board(level, work, marks):
    train = work["train"]
    meshes = gears.meshes(level, train)
    used = {item[0] for item in train}
    pitched = len({p for w in level["wheels"] for p in w["pitch"]} | set(level["pitch"])) > 1
    wheels = [{"letter": _letter(i), "teeth": w["teeth"], "pitch": w["pitch"], "used": i in used} for i, w in enumerate(level["wheels"])]
    chain = []
    for item in train:
        near, far = gears.faces(level, item)
        chain.append({"letter": _letter(item[0]), "near": list(near), "far": list(far), "double": len(level["wheels"][item[0]]["teeth"]) == 2})
    return {"driver": [level["driver"], level["pitch"][0]], "output": [level["output"], level["pitch"][1]], "axles": level["axles"], "wheels": wheels, "train": chain,
            "meshes": [a[1] == b[1] for a, b in meshes], "pitched": pitched, "budget": level["budget"], "teeth": gears.teeth_used(level, train),
            "target": list(level["target"]), "same": level["same"], "turns": gears.fits(level, train), "done": solved(level, work), "marks": marks}
