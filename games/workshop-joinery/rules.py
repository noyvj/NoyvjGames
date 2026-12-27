"""Workshop Joinery: fit timber pieces into a frame with no gaps. The rules module shared/workshop_core.py drives; no DOM, no clock, no luck.

A board is {"placed": {letter: [row, col, turns]}}: (row, col) is where the piece's first square (reading order, after turning) sits."""

import levels
import solver

CHAPTERS = levels.CHAPTERS
THING, THINGS = "frame", "frames"
REWARD_TITLE, REWARD_TITLE_ONE = "Building types", "New building type"
TIMBER = ("oak", "pine", "walnut", "beech", "larch", "cherry", "willow", "birch", "rowan", "yew", "elm", "ash", "alder", "lime")

LABELS = {
    "first_solve": "First Joint", "five_solves": "Steady Hands", "one_chapter": "A Whole Wall", "half_way": "Halfway up the Rafters",
    "all_solved": "Master Joiner", "own_hands": "By Eye", "second_opinion": "Second Opinion", "big_frame": "Big Timbers",
}
EXTRA = (
    ("big_frame", "Solve a frame made of 8 or more pieces.", 1,
     lambda w: sum(1 for i in w.solved_ids if len(info(w.by_id[i])[1]) >= 8)),
)
ABOUT = {
    "framing": "The builder has a pile of cut timber and a frame chalked on the floor. Every piece belongs somewhere, and a filled frame "
               "teaches the workshop a new kind of building. The builder and the buildings are invented.",
    "how": [
        "Pick a timber piece from the rack, turn it if you like, then tap the square where its dotted corner should go.",
        "Tap a piece already in the frame to lift it out again.",
        "Fill every square of the frame with no gaps. Pieces turn but never flip.",
        "Keys: arrows move across the frame, R turns the chosen piece, U undoes, C clears, N goes to the next frame, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every frame is proved fillable by a solver.",
               "Every frame is open from the start."],
}

_INFO = {}


def info(level):
    """(frame squares, {letter: squares of the stored answer}) for a level, worked out once."""
    if level["id"] not in _INFO:
        _INFO[level["id"]] = solver.parse(level["picture"])
    return _INFO[level["id"]]


def base_turns(level, letter):
    """How a piece lies on the rack before it is touched: as it fits in the first chapter, turned after that."""
    if level["id"].startswith("a"):
        return 0
    return (ord(letter) + ord(level["id"][0]) + int(level["id"][1:])) % 4


def shape(level, letter, turns):
    """The piece's squares relative to its first square, `turns` quarter turns from how it lies on the rack."""
    return solver.turn(info(level)[1][letter], base_turns(level, letter) + turns)


def squares(level, letter, place):
    r, c, turns = place
    return [(r + dr, c + dc) for dr, dc in shape(level, letter, turns)]


def occupied(level, placed):
    return {s: letter for letter, place in placed.items() for s in squares(level, letter, place)}


def start(level):
    return {"placed": {}}


def solved(level, work):
    frame, pieces = info(level)
    return len(work["placed"]) == len(pieces) and set(occupied(level, work["placed"])) == frame


def fit(level, placed, letter, turns, r, c):
    """Where the piece goes when square (r, c) is tapped: its first square if it fits there, otherwise any of its squares. None if no way."""
    frame = info(level)[0]
    taken = occupied(level, {k: v for k, v in placed.items() if k != letter})
    cells = shape(level, letter, turns)
    for dr, dc in cells:
        at = [r - dr, c - dc, turns]
        if all(s in frame and s not in taken for s in squares(level, letter, at)):
            return at
    return None


def move(level, work, request):
    pieces = info(level)[1]
    placed = dict(work["placed"])
    letter, what = request.get("piece"), request.get("do")
    if not isinstance(letter, str) or letter not in pieces:
        return None, "There is no such piece."
    if what == "lift":
        if letter not in placed:
            return None, "That piece is still on the rack."
        del placed[letter]
        return {"placed": placed}, "Piece %s is back on the rack." % letter
    if what != "place":
        return None, "There is no such move."
    turns, r, c = request.get("turns"), request.get("r"), request.get("c")
    if not all(type(v) is int for v in (turns, r, c)) or not 0 <= turns <= 3:
        return None, "There is no such move."
    at = fit(level, placed, letter, turns, r, c)
    if at is None:
        return None, "Piece %s does not fit there." % letter
    placed[letter] = at
    return {"placed": placed}, "Piece %s is in." % letter


def clean(level, data):
    pieces = info(level)[1]
    frame = info(level)[0]
    placed = data.get("placed") if isinstance(data, dict) else None
    if not isinstance(placed, dict):
        return None
    out, taken = {}, set()
    for letter, place in placed.items():
        if (letter not in pieces or not isinstance(place, list) or len(place) != 3 or not all(type(v) is int for v in place)
                or not 0 <= place[2] <= 3):
            return None
        cells = set(squares(level, letter, place))
        if not cells <= frame or cells & taken:
            return None
        taken |= cells
        out[letter] = list(place)
    return {"placed": out}


def place_of(level, letter, cells):
    """The [row, col, turns] that puts a piece on exactly these squares."""
    cells = sorted(cells)
    want = solver.normal(cells)
    for turns in range(4):
        if shape(level, letter, turns) == want:
            return [cells[0][0], cells[0][1], turns]
    raise ValueError("not this piece: " + letter)


def solution(level, work):
    """A full answer that keeps the pieces already placed when one exists; otherwise the stored answer. -> (squares by letter, kept?)."""
    frame, pieces = info(level)
    kept = {k: squares(level, k, v) for k, v in work["placed"].items()}
    found = solver.solve(frame, pieces, kept)
    if found:
        return found[0], True
    return {k: tuple(v) for k, v in pieces.items()}, False


def answer(level, work):
    found, _ = solution(level, work)
    return {"placed": {letter: place_of(level, letter, cells) for letter, cells in sorted(found.items())}}


def _spot(cells):
    r, c = sorted(cells)[0]
    return "row %d, column %d" % (r + 1, c + 1)


def hint(level, work):
    found, kept = solution(level, work)
    placed = work["placed"]
    if not kept:
        wrong = [k for k in sorted(placed) if set(squares(level, k, placed[k])) != set(found[k])]
        letter = wrong[0]
        return {"nudge": "Something on the frame blocks the finish. Look again at piece %s." % letter,
                "hint": "Lift piece %s. Its place starts at %s, marked with dashes." % (letter, _spot(found[letter])),
                "answer": "The answer button lifts what is wrong and fills the whole frame.",
                "marks": {"piece": letter, "cells": [list(s) for s in found[letter]]}}
    waiting = sorted((k for k in found if k not in placed), key=lambda k: min(found[k]))
    letter = waiting[0]
    return {"nudge": "Think about piece %s next: it has a place near %s." % (letter, _spot(found[letter])),
            "hint": "Piece %s covers the dashed squares." % letter,
            "answer": " ".join("%s starts at %s." % (k, _spot(found[k])) for k in waiting),
            "marks": {"piece": letter, "cells": [list(s) for s in found[letter]]}}


def status(level, work):
    pieces = info(level)[1]
    if solved(level, work):
        return "The frame is full. Every joint is tight."
    left = len(info(level)[0]) - len(occupied(level, work["placed"]))
    return "%d of %d pieces in, %d squares still open." % (len(work["placed"]), len(pieces), left)


def board(level, work, marks):
    frame, pieces = info(level)
    taken = occupied(level, work["placed"])
    rows, cols = len(level["picture"]), len(level["picture"][0])
    rack = []
    for i, letter in enumerate(sorted(pieces)):
        rack.append({"id": letter, "tone": i % 10, "timber": TIMBER[i], "placed": letter in work["placed"],
                     "turn": work["placed"].get(letter, [0, 0, 0])[2],
                     "shapes": [[list(s) for s in shape(level, letter, t)] for t in range(4)]})
    cells = [[({"piece": taken.get((r, c), "")} if (r, c) in frame else None) for c in range(cols)] for r in range(rows)]
    return {"rows": rows, "cols": cols, "cells": cells, "pieces": rack, "marks": marks}
