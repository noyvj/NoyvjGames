"""Sealed Doors: open the bunker's locks by reasoning. The rules module shared/workshop_core.py drives; no DOM, no clock, no luck.

A lever-bank board is {"pressed": [lever, ...]}; every other lock is {"dials": [...], "tries": wrong tries, "open": bool}. The solvers are locks.py."""

import levels
import locks

CHAPTERS = levels.CHAPTERS
THING, THINGS = "door", "doors"
REWARD_TITLE, REWARD_TITLE_ONE = "Bunker stores", "Behind the door"
BEST_WORDS = "cleanly"
SHAPES = ("circle", "triangle", "square", "star", "moon", "drop", "cross", "ring")
STEPS = (-100, -10, -1, 1, 10, 100)
MOST = 999
MOST_PULLS = 200

SPECIALISATIONS = [("spec_pumps", "Pumpwright"), ("spec_seeds", "Seed Keeper"), ("spec_lamps", "Lamp Maker"),
                   ("spec_maps", "Map Reader"), ("spec_medic", "Field Medic"), ("spec_archive", "Archivist")]

LABELS = dict({
    "first_solve": "First Door", "five_solves": "Lock Listener", "one_chapter": "A Whole Section", "half_way": "Halfway In",
    "all_solved": "Keeper of the Bunker", "own_hands": "Unprompted", "second_opinion": "Second Opinion", "best_one": "Clean Opening",
    "best_ten": "Ten Quiet Locks", "best_all": "Not One Rattle",
}, **dict(SPECIALISATIONS))
ABOUT = {
    "framing": "Under the mine is an old bunker, sealed section by section. Every door has a lock you can reason out, and every section you clear "
               "gives the town a new specialisation. The bunker is invented.",
    "how": [
        "Shape code: deduce the code from earlier tries. A code never repeats a shape.",
        "Shelf order: put the things in order so that every note is true. Tap one place, then another, to swap them.",
        "Lever bank: each lever flips the lamps written on it. Light every lamp.",
        "Number plates follow one of these rules: the same step each time; a step that grows or shrinks by the same amount; times a number then add a "
        "number; each plate is the two before plus a number; or two patterns taking turns, each with its own steady step.",
        "Set your answer and press Try the door. A wrong try costs nothing but the clean record. A clean lever bank uses the fewest pulls.",
        "Keys: Tab and Enter work every control, T tries the door, U undoes, C clears, N goes to the next door, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: a wrong try never locks a door.", "No luck: every lock has one answer, checked by trying them all.",
               "Every door is open to try from the start."],
}


def _opened(ids):
    return lambda workshop: sum(1 for i in ids if i in workshop.solved_ids)


EXTRA = [(spec, "Open all %d %s doors." % (len(chapter["levels"]), chapter["title"]), len(chapter["levels"]), _opened([lv["id"] for lv in chapter["levels"]]))
         for (spec, _), chapter in zip(SPECIALISATIONS, CHAPTERS)]


def specialisations(solved_ids):
    """The sections fully opened: what the dream game's buildings will read."""
    return [c["title"] for c in CHAPTERS if all(lv["id"] in solved_ids for lv in c["levels"])]


def _lamp(level):
    return level["kind"] == "lamps"


def start(level):
    if _lamp(level):
        return {"pressed": []}
    kind = level["kind"]
    dials = [0] * level["slots"] if kind == "code" else list(range(len(level["items"]))) if kind == "order" else [level["terms"][-1]] * 2
    return {"dials": dials, "tries": 0, "open": False}


def _state(level, work):
    return locks.lamps_after(level["start"], level["levers"], work["pressed"])


def solved(level, work):
    return _state(level, work) == (1 << level["lamps"]) - 1 if _lamp(level) else work["open"]


def score(level, work):
    return len(work["pressed"]) if _lamp(level) else work["tries"]


def par(level):
    return len(level["solution"]) if _lamp(level) else 0


def score_words(level, work):
    n = score(level, work)
    if _lamp(level):
        return "%d lever%s pulled. It can be done in %d." % (n, "" if n == 1 else "s", par(level))
    return "No wrong try so far." if not n else "%d wrong tr%s. Clear the door for a clean opening." % (n, "y" if n == 1 else "ies")


def move(level, work, request):
    what, kind = request.get("do"), level["kind"]
    allowed = {"code": ("dial", "try"), "order": ("swap", "try"), "sequence": ("dial", "try"), "lamps": ("lever",)}[kind]
    if what not in allowed:
        return None, "There is no such move."
    if solved(level, work):
        return None, "The door is open. Clear to close it again."
    if what == "lever":
        i = request.get("i")
        if type(i) is not int or not 0 <= i < len(level["levers"]):
            return None, "There is no such lever."
        if len(work["pressed"]) >= MOST_PULLS:
            return None, "The levers are worn out. Press Clear."
        return {"pressed": work["pressed"] + [i]}, "Lever %d pulled." % (i + 1)
    new = {"dials": list(work["dials"]), "tries": work["tries"], "open": False}
    if what == "try":
        if new["dials"] == level["solution"]:
            new["open"] = True
            return new, "The door swings open."
        new["tries"] = min(new["tries"] + 1, MOST)
        return new, "The door stays shut."
    i = request.get("i")
    if type(i) is not int or not 0 <= i < len(new["dials"]):
        return None, "There is no such dial."
    if what == "swap":
        j = request.get("j")
        if type(j) is not int or not 0 <= j < len(new["dials"]) or i == j:
            return None, "Pick two different places."
        new["dials"][i], new["dials"][j] = new["dials"][j], new["dials"][i]
        return new, "Swapped."
    by = request.get("by")
    if type(by) is not int or by not in (STEPS if kind == "sequence" else (-1, 1)):
        return None, "The dial does not turn that way."
    value = (new["dials"][i] + by) % level["symbols"] if kind == "code" else max(0, min(MOST, new["dials"][i] + by))
    if value == new["dials"][i]:
        return None, "The dial is at its end."
    new["dials"][i] = value
    return new, "Set to %s." % (SHAPES[value] if kind == "code" else value)


def clean(level, data):
    if not isinstance(data, dict):
        return None
    if _lamp(level):
        pressed = data.get("pressed")
        if set(data) != {"pressed"} or not isinstance(pressed, list) or len(pressed) > MOST_PULLS:
            return None
        if not all(type(i) is int and 0 <= i < len(level["levers"]) for i in pressed):
            return None
        return {"pressed": list(pressed)}
    if set(data) != {"dials", "tries", "open"}:
        return None
    dials, tries, opened, kind = data["dials"], data["tries"], data["open"], level["kind"]
    size = len(start(level)["dials"])
    if not isinstance(dials, list) or len(dials) != size or not all(type(v) is int for v in dials):
        return None
    top = {"code": level.get("symbols", 1) - 1, "order": size - 1, "sequence": MOST}[kind]
    if not all(0 <= v <= top for v in dials) or (kind == "order" and len(set(dials)) != size):
        return None
    if type(tries) is not int or not 0 <= tries <= MOST or type(opened) is not bool or (opened and dials != level["solution"]):
        return None
    return {"dials": list(dials), "tries": tries, "open": opened}


def answer(level, work):
    if _lamp(level):
        return {"pressed": list(level["solution"])}
    return {"dials": list(level["solution"]), "tries": work["tries"], "open": True}


def note(level, clue):
    """One shelf note in words."""
    words = level["items"]
    a = words[clue[1]]
    if clue[0] == "end":
        return "The %s is at one of the ends." % a
    if clue[0] == "at":
        return "The %s is in place %d from the left." % (a, clue[2] + 1)
    b = words[clue[2]]
    return {"left": "The %s is somewhere left of the %s.", "beside": "The %s is right beside the %s.",
            "apart": "The %s is not beside the %s.", "between": "Exactly one thing sits between the %s and the %s."}[clue[0]] % (a, b)


def _lamp_list(mask, lamps):
    return [i + 1 for i in range(lamps) if mask >> i & 1]


RULE_WORDS = {"add": "Compare each plate with the one before it.", "grow": "Write down the steps between plates, then the steps between those.",
              "weave": "Read every other plate.", "times": "Each plate is much bigger than the last: try multiplying.",
              "sum": "Look at what two plates make together."}


def hint(level, work):
    kind, want = level["kind"], level["solution"]
    if kind == "lamps":
        need = locks.fewest_levers(_state(level, work), level["levers"], level["lamps"])
        if not need:
            return {"nudge": "Every lamp is lit.", "hint": "Nothing more is needed.", "answer": "Nothing more is needed.", "marks": {}}
        return {"nudge": "A lever pulled twice does nothing, so each needs one pull at most.", "hint": "Pull lever %d." % (need[0] + 1),
                "answer": "Pull levers %s." % ", ".join(str(i + 1) for i in need), "marks": {"lever": need[0]}}
    wrong = [i for i, v in enumerate(work["dials"]) if v != want[i]]
    at = wrong[0] if wrong else 0
    marks = {"dial": at}
    ready = None if wrong else "Everything is set right. Press Try the door."
    if kind == "code":
        least = min(range(len(level["clues"])), key=lambda i: level["clues"][i]["place"] + level["clues"][i]["other"])
        return {"nudge": "Start with try %d: it shares the fewest shapes with the code." % (least + 1),
                "hint": ready or "Place %d holds the %s." % (at + 1, SHAPES[want[at]]),
                "answer": "The code is %s." % ", ".join(SHAPES[v] for v in want), "marks": marks}
    if kind == "order":
        words = ", ".join(level["items"][v] for v in want)
        return {"nudge": "Start from the note: %s" % note(level, level["clues"][0]),
                "hint": ready or "Place %d holds the %s." % (at + 1, level["items"][want[at]]), "answer": "From the left: %s." % words, "marks": marks}
    return {"nudge": RULE_WORDS[level["family"]], "hint": ready or ("The next plate is %d." % want[0] if at == 0 else "The plate after that is %d." % want[1]),
            "answer": "The next two plates are %d and %d." % (want[0], want[1]), "marks": marks}


def status(level, work):
    if solved(level, work):
        return "The door is open."
    if _lamp(level):
        lit = bin(_state(level, work)).count("1")
        return "%d of %d lamps lit." % (lit, level["lamps"])
    return {"code": "Set the shapes, then try the door.", "order": "Set the shelf, then try the door.",
            "sequence": "Set the two missing plates, then try the door."}[level["kind"]]


def board(level, work, marks):
    kind = level["kind"]
    out = {"kind": kind, "done": solved(level, work), "marks": marks}
    if kind == "lamps":
        state = _state(level, work)
        out.update(lamps=[bool(state >> i & 1) for i in range(level["lamps"])],
                   levers=[{"lamps": _lamp_list(m, level["lamps"]), "up": work["pressed"].count(i) % 2 == 1} for i, m in enumerate(level["levers"])])
        return out
    out["dials"] = list(work["dials"])
    if kind == "code":
        out.update(shapes=list(SHAPES[:level["symbols"]]),
                   clues=[{"shapes": [SHAPES[v] for v in c["code"]], "place": c["place"], "other": c["other"]} for c in level["clues"]])
    elif kind == "order":
        out.update(items=[level["items"][v] for v in work["dials"]], notes=[note(level, c) for c in level["clues"]])
    else:
        out["terms"] = list(level["terms"])
    return out
