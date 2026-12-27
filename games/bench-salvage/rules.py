"""Strip Down: take a broken machine apart to get the wanted parts out, with as few moves as you can. The rules module shared/workshop_core.py drives;
no DOM, no clock, no luck.

A board is {"out": [part ids in the order they were pulled]}. The mechanics are in teardown.py."""

import levels
import teardown

CHAPTERS = levels.CHAPTERS
THING, THINGS = "machine", "machines"
REWARD_TITLE, REWARD_TITLE_ONE = "Recovered parts", "Safe in the tray"
BEST_WORDS = "with the fewest moves"

LABELS = {
    "first_solve": "First Screw", "five_solves": "Steady Hands", "one_chapter": "A Full Tray", "half_way": "Half the Scrap",
    "all_solved": "Master Stripper", "own_hands": "By Eye", "second_opinion": "Second Opinion", "best_one": "No Wasted Motion",
    "best_ten": "Ten Clean Jobs", "best_all": "Every Move Counted",
}
ABOUT = {
    "framing": "Old machines come to the bench broken. Take them apart just far enough to save the parts still worth having. The machines are invented.",
    "how": [
        "Parts lie on top of each other. A part comes out only when nothing lies over it. The list says what covers each one.",
        "Each part needs its own tool. You start with the screwdriver, and changing tool costs one extra move.",
        "A part with a catch also needs one of the parts it names to be out first, either one will do.",
        "Some machines want the parts in the listed order. A part taken too early is refused.",
        "You only need the wanted parts, marked with a star. Extra pulls are allowed, but they cost moves.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is broken by pulling: a held part simply does not move.", "No luck: every machine is searched in every order.",
               "Every machine is open from the start."],
}


def start(level):
    return {"out": []}


def solved(level, work):
    return teardown.done(level, work["out"])


def score(level, work):
    return teardown.cost(level, work["out"])


def par(level):
    return teardown.cost(level, level["solution"])


def score_words(level, work):
    return "%d move%s used (pulls and tool changes). The fewest possible is %d." % (score(level, work), "" if score(level, work) == 1 else "s", par(level))


def _name(level, pid):
    p = teardown.part(level, pid)
    return "%s (%s)" % (p["name"].lower(), p["letter"])


def move(level, work, request):
    pid, out = request.get("part"), list(work["out"])
    if request.get("do") != "pull" or not isinstance(pid, str) or pid not in [p["id"] for p in level["parts"]]:
        return None, "There is no such part."
    if pid in out:
        return None, "That part is already out."
    covers, catches = teardown.held_by(level, pid, out)
    if covers:
        return None, "Held: the %s lies over it." % _name(level, covers[-1])
    if catches:
        return None, "Its catch holds. Take out the %s first." % " or the ".join(_name(level, q) for q in catches[0])
    early = teardown.out_of_turn(level, pid, out)
    if early:
        return None, "Not yet: the %s has to come out first." % _name(level, early)
    before = teardown.part(level, out[-1])["tool"] if out else teardown.FIRST_TOOL
    tool = teardown.part(level, pid)["tool"]
    words = "Changed to the %s and took out the %s." % (tool, _name(level, pid)) if tool != before else "Took out the %s." % _name(level, pid)
    return {"out": out + [pid]}, words


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"out"} or not isinstance(data["out"], list):
        return None
    ids = [p["id"] for p in level["parts"]]
    out = []
    for pid in data["out"]:
        if not isinstance(pid, str) or pid not in ids or not teardown.free(level, pid, out):
            return None
        out.append(pid)
    return {"out": out}


def answer(level, work):
    more = teardown.cheapest(level, work["out"])
    out = work["out"] + (more or [])
    return {"out": out if more is not None and teardown.cost(level, out) <= par(level) else list(level["solution"])}


def hint(level, work):
    out = work["out"]
    whole = "A cheapest order from the start: %s." % ", ".join(_name(level, pid) for pid in level["solution"])
    if solved(level, work):
        return {"nudge": "Every wanted part is out.", "hint": "Nothing more is needed.", "answer": whole, "marks": {}}
    target = next(pid for pid in level["wanted"] if pid not in out)
    covers, catches = teardown.held_by(level, target, out)
    nudge = "The %s is %s." % (_name(level, target), "covered by %d part%s" % (len(covers), "" if len(covers) == 1 else "s") if covers else
                               "held by a catch" if catches else "free to take")
    more = teardown.cheapest(level, out) or []
    words = "A cheapest way on from here takes out the %s next." % _name(level, more[0]) if more else "Undo a step and try another order."
    return {"nudge": nudge, "hint": words, "answer": whole, "marks": {"parts": more[:1]}}


def status(level, work):
    left = [pid for pid in level["wanted"] if pid not in work["out"]]
    if not left:
        return "Every wanted part is in the tray."
    return "%d wanted part%s still in the machine. %d move%s used." % (len(left), "" if len(left) == 1 else "s", score(level, work), "" if score(level, work) == 1 else "s")


def board(level, work, marks):
    out = work["out"]
    letters = {p["id"]: p["letter"] for p in level["parts"]}
    parts = []
    for p in level["parts"]:
        covers, catches = teardown.held_by(level, p["id"], out)
        wanted = level["wanted"].index(p["id"]) + 1 if p["id"] in level["wanted"] else 0
        parts.append({"id": p["id"], "letter": p["letter"], "name": p["name"], "tool": p["tool"], "rect": list(p["rect"]), "out": p["id"] in out, "wanted": wanted,
                      "covered": [letters[q] for q in covers], "catches": [[letters[q] for q in group] for group in catches],
                      "free": teardown.free(level, p["id"], out)})
    return {"parts": parts, "ordered": level["ordered"], "tool": teardown.part(level, out[-1])["tool"] if out else teardown.FIRST_TOOL,
            "tray": [letters[q] for q in out], "done": solved(level, work), "marks": marks}
