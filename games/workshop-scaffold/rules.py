"""Scaffold Climb: build a way up from the ground to the gap in the roof with the pieces in the pile. Rules module for
shared/workshop_core.py; no DOM, no clock, no luck.

A board is {"path": [[piece, direction], ...]} from the foot upward (climbing.py)."""

import climbing
import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "roof", "roofs"
REWARD_TITLE, REWARD_TITLE_ONE = "Roofs closed", "New roof closed"
BEST_WORDS = "with the fewest pieces"

LABELS = {
    "first_solve": "First Rung", "five_solves": "Head for Heights", "one_chapter": "Dry Under Cover", "half_way": "Halfway up the Ladder",
    "all_solved": "Master Roofer", "own_hands": "Found My Own Way", "second_opinion": "Second Opinion", "best_one": "Straight Up",
    "best_ten": "Light Load", "best_all": "Not a Plank Spare", "lamplighter": "Lamplighter", "tall_house": "Tall House",
}
EXTRA = (
    ("lamplighter", "Solve a climb with a lantern to pass.", 1, lambda w: sum(1 for i in w.solved_ids if climbing.find(w.by_id[i]["site"], "o"))),
    ("tall_house", "Solve one of the tall houses.", 1, lambda w: sum(1 for i in w.solved_ids if i.startswith("d"))),
)
ABOUT = {
    "framing": "There is a hole in the roof and a pile of ladders and planks on the ground. Put them together into a way up. "
               "The houses are invented, and nobody ever falls.",
    "how": [
        "The scaffold grows from its foot. Every square it can reach next is marked: tap one to add the piece that goes there.",
        "Ladders go straight up (2 or 3), planks go level (2 or 3), a brace goes one up and one across.",
        "A plank cannot follow a plank: the run would sag. Nothing passes through walls or through scaffold already built.",
        "Finish exactly on the roof gap, having passed every lantern on the way.",
        "Keys: arrows move across the site, Backspace takes back the last piece, U undoes, C clears, N goes to the next roof, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nobody falls and nothing is lost: take pieces back as often as you like.",
               "No luck: every roof is proved reachable with the pieces given.", "Every roof is open from the start."],
}

_PAR = {}


def path_of(work):
    return [tuple(step) for step in work["path"]]


def start(level):
    return {"path": []}


def solved(level, work):
    return climbing.reached(level["site"], path_of(work))


def par(level):
    if level["id"] not in _PAR:
        _PAR[level["id"]] = climbing.shortest(level)
    return len(_PAR[level["id"]])


def score(level, work):
    return len(work["path"])


def _name(piece, direction):
    return "%s %s" % (climbing.NAMES[piece], direction)


def move(level, work, request):
    what = request.get("do")
    path = path_of(work)
    if what == "back":
        if not path:
            return None, "There is nothing built yet."
        piece, _ = path.pop()
        return {"path": [list(s) for s in path]}, "The %s goes back on the pile." % climbing.NAMES[piece]
    piece, direction = request.get("piece"), request.get("dir")
    if what != "add" or not isinstance(piece, str) or piece not in climbing.PIECES or not isinstance(direction, str):
        return None, "There is no such move."
    if solved(level, work):
        return None, "The roof is reached. Take a piece back to try another way."
    for p, d, _ in climbing.next_moves(level, path):
        if (p, d) == (piece, direction):
            return {"path": work["path"] + [[piece, direction]]}, "Added a %s." % _name(piece, direction)
    return None, "That piece does not fit there."


def clean(level, data):
    path = data.get("path") if isinstance(data, dict) else None
    if not isinstance(path, list) or len(path) > 40:
        return None
    work = start(level)
    for step in path:
        if not isinstance(step, list) or len(step) != 2 or not all(isinstance(v, str) for v in step):
            return None
        work, _ = move(level, work, {"do": "add", "piece": step[0], "dir": step[1]})
        if work is None:
            return None
    return work


def score_words(level, work):
    return "Pieces used: %d. The fewest that reach the gap: %d." % (len(work["path"]), par(level))


def status(level, work):
    if solved(level, work):
        return "The roof is reached."
    site, path = level["site"], path_of(work)
    covered = set(climbing.walk(site, path)[0])
    missed = sum(1 for spot in climbing.find(site, "o") if spot not in covered)
    at_gap = climbing.walk(site, path)[1] == climbing.find(site, "G")[0]
    if at_gap and missed:
        return "At the gap, but %d lantern%s still to pass." % (missed, " is" if missed == 1 else "s are")
    if not climbing.next_moves(level, path):
        return "No piece fits from here. Take one back."
    return "%d piece%s up." % (len(path), "" if len(path) == 1 else "s") + (" Lanterns still to pass: %d." % missed if missed else "")


def answer(level, work):
    par(level)
    return {"path": [list(s) for s in _PAR[level["id"]]]}


def hint(level, work):
    par(level)
    best = _PAR[level["id"]]
    path = path_of(work)
    words = "From the foot: " + ", ".join(_name(p, d) for p, d in best) + "."
    keep = len(path)
    while keep >= 0:
        done = climbing.shortest(level, path[:keep])
        if done:
            break
        keep -= 1
    if keep < len(path):
        extra = len(path) - keep
        return {"nudge": "This way cannot reach the gap with what is left.",
                "hint": "Take back the last %s." % ("piece" if extra == 1 else "%d pieces" % extra), "answer": words, "marks": {}}
    piece, direction = done[keep]
    end = climbing.cells_of(climbing.walk(level["site"], path)[1], piece, direction)[-1]
    return {"nudge": "The next piece could be a %s." % climbing.NAMES[piece], "hint": "Add the %s: its end is the dashed square." % _name(piece, direction),
            "answer": words, "marks": {"cell": list(end)}}


def board(level, work, marks):
    site, path = level["site"], path_of(work)
    scaffold, at = {}, climbing.find(site, "S")[0]
    for i, (piece, direction) in enumerate(path, 1):
        cells = climbing.cells_of(at, piece, direction)
        for cell in cells:
            scaffold[cell] = {"step": i, "kind": "ladder" if piece.startswith("L") else "plank" if piece.startswith("P") else "brace",
                              "dir": direction}
        at = cells[-1]
    moves = [] if solved(level, work) else [{"piece": p, "dir": d, "end": list(c[-1]), "name": _name(p, d)} for p, d, c in climbing.next_moves(level, path)]
    left = climbing.counts_left(level, path)
    return {
        "site": site, "end": list(at), "marks": marks, "moves": moves,
        "scaffold": [dict(v, r=k[0], c=k[1]) for k, v in sorted(scaffold.items())],
        "pile": [{"id": p, "name": climbing.NAMES[p], "length": sum(climbing.PIECES[p][:2]) if p != "S" else 1, "left": left[p]} for p in sorted(level["stock"])],
    }
