"""Wiring Diagram: rewire a tangled board so it matches its schematic, with as little wire as you can. The rules module shared/workshop_core.py drives;
no DOM, no clock, no luck.

A board is {"wires": [[screw, screw], ...]}. The mechanics are in wiring.py."""

import levels
import wiring

CHAPTERS = levels.CHAPTERS
THING, THINGS = "board", "boards"
REWARD_TITLE, REWARD_TITLE_ONE = "Mended boards", "Wired as drawn"
BEST_WORDS = "with the least wire"

LABELS = {
    "first_solve": "First Join", "five_solves": "Tidy Screws", "one_chapter": "A Full Crate", "half_way": "Half the Looms",
    "all_solved": "Master Fitter", "own_hands": "By Eye", "second_opinion": "Second Opinion", "best_one": "Short and Sweet",
    "best_ten": "Ten Neat Looms", "best_all": "Not an Inch Spare",
}
ABOUT = {
    "framing": "Someone has wired these boards by guesswork. Read the schematic, cut the wrong wires and run the right ones. The boards are invented.",
    "how": [
        "Each part on the board has two screws, a and b. The schematic shows which net each screw belongs to.",
        "Screws in one net must all be joined, directly or one after another. Screws in different nets must not be joined at all.",
        "Tap one screw, then another, to run a wire. Do the same again, or use the list, to cut it.",
        "A screw holds two wire ends at most. On flat boards wires may not cross or lie on top of each other.",
        "Wire is counted along the grid: across plus down. The least wire is the best result.",
    ],
    "pledge": ["Nothing is timed.", "Nothing sparks or burns: a wrong wire just has to be cut.", "No luck: every board is checked by trying every way to chain each net.",
               "Every board is open from the start."],
}


def _pack(wires):
    return {"wires": [list(w) for w in sorted({wiring.key(a, b) for a, b in wires})]}


def start(level):
    return _pack(level["tangle"])


def solved(level, work):
    return wiring.matches(level, work["wires"])


def score(level, work):
    return wiring.total(wiring.positions(level), work["wires"])


def par(level):
    return wiring.total(wiring.positions(level), level["solution"])


def score_words(level, work):
    return "%d length%s of wire on the board. A right wiring needs at least %d." % (score(level, work), "" if score(level, work) == 1 else "s", par(level))


def _screw(pin):
    tag, _, i = pin.partition(":")
    return tag + "ab"[int(i)]


def move(level, work, request):
    a, b, do = request.get("a"), request.get("b"), request.get("do")
    where = wiring.positions(level)
    if do not in ("wire", "cut") or not isinstance(a, str) or not isinstance(b, str) or a not in where or b not in where:
        return None, "There is no such screw."
    wires = [wiring.key(x, y) for x, y in work["wires"]]
    pair = wiring.key(a, b)
    if do == "cut":
        if pair not in wires:
            return None, "Those screws have no wire between them."
        return _pack(w for w in wires if w != pair), "Cut %s to %s." % (_screw(pair[0]), _screw(pair[1]))
    reason = wiring.can_add(level, wires, a, b)
    if reason:
        return None, reason
    return _pack(wires + [pair]), "Wired %s to %s." % (_screw(pair[0]), _screw(pair[1]))


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"wires"} or not isinstance(data["wires"], list):
        return None
    where = wiring.positions(level)
    wires = []
    for w in data["wires"]:
        if not isinstance(w, list) or len(w) != 2 or not all(isinstance(p, str) and p in where for p in w) or wiring.can_add(level, wires, w[0], w[1]):
            return None
        wires.append(wiring.key(*w))
    return _pack(wires)


def answer(level, work):
    return _pack(level["solution"])


def _list(wires):
    return ", ".join("%s to %s" % (_screw(a), _screw(b)) for a, b in wires)


def hint(level, work):
    wires = [wiring.key(a, b) for a, b in work["wires"]]
    plan = [wiring.key(a, b) for a, b in level["solution"]]
    whole = "A shortest wiring: %s." % _list(plan)
    if solved(level, work) and score(level, work) <= par(level):
        return {"nudge": "The board matches the schematic.", "hint": "Nothing more is needed.", "answer": whole, "marks": {}}
    wrong = [w for w in wires if w not in plan]
    missing = [w for w in plan if w not in wires]
    crossed = [w for w in wires if not any(w[0] in n and w[1] in n for n in level["nets"])]
    if crossed:
        nudge = "%s and %s are not in the same net in the schematic." % (_screw(crossed[0][0]), _screw(crossed[0][1]))
    else:
        nudge = "%d of %d nets are joined as drawn." % (wiring.nets_done(level, wires), len(level["nets"]))
    if wrong:
        words, marks = "In a shortest wiring there is no wire %s. Cut it." % _list(wrong[:1]), {"cut": list(wrong[0])}
    else:
        words, marks = "In a shortest wiring, run %s." % _list(missing[:1]), {"wire": list(missing[0])}
    return {"nudge": nudge, "hint": words, "answer": whole, "marks": marks}


def status(level, work):
    done = wiring.nets_done(level, work["wires"])
    if wiring.matches(level, work["wires"]):
        return "Every net is joined as drawn."
    return "%d of %d nets joined as drawn." % (done, len(level["nets"]))


def board(level, work, marks):
    where = wiring.positions(level)
    wires = [list(w) for w in work["wires"]]
    pins = [{"id": pin, "label": _screw(pin), "r": at[0], "c": at[1], "ends": wiring.degree(wires, pin)} for pin, at in where.items()]
    net_of = {pin: i + 1 for i, net in enumerate(level["nets"]) for pin in net}
    parts = [{"tag": p["tag"], "type": p["type"], "pins": ["%s:0" % p["tag"], "%s:1" % p["tag"]], "nets": [net_of.get("%s:0" % p["tag"], 0), net_of.get("%s:1" % p["tag"], 0)]}
             for p in level["parts"]]
    return {"w": level["w"], "h": level["h"], "nocross": level["nocross"], "pins": pins, "parts": parts, "nets": len(level["nets"]), "wires": wires,
            "length": score(level, work), "done": solved(level, work), "marks": marks}
