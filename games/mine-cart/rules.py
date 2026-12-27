"""Cart Line: lay straights, curves and switches so carts can run from every face to the lift. The rules module shared/workshop_core.py drives; no DOM,
no clock, no luck.

A board is {"track": [[r, c, kind, turn], ...]}. The pieces and the solver are track.py."""

import levels
import track

CHAPTERS = levels.CHAPTERS
THING, THINGS = "line", "lines"
REWARD_TITLE, REWARD_TITLE_ONE = "Running lines", "Carts rolling"
BEST_WORDS = "with the fewest pieces"
KINDS = ("straight", "curve", "switch")

LABELS = {
    "first_solve": "First Cart", "five_solves": "Track Layer", "one_chapter": "A Whole Level", "half_way": "Halfway to the Lift",
    "all_solved": "Master of the Road", "own_hands": "By Your Own Route", "second_opinion": "Second Opinion", "best_one": "No Wasted Rail",
    "best_ten": "Ten Lean Lines", "best_all": "The Leanest Pit",
}
ABOUT = {
    "framing": "The ore is at the faces and the lift is at the top. Lay track from one to the other and the carts start rolling. The mine is invented.",
    "how": [
        "Pick a straight, a curve or a switch, then tap the floor. It turns itself to meet what is beside it.",
        "Tap the same kind again to turn the piece. Pick Take up to remove one.",
        "Every face and the lift take one track each. No track may end at rock, a wall or bare floor.",
        "A switch joins three ways, which is how two faces share one road. The yard holds a set number of each piece.",
        "Keys: arrows move, Enter acts, 1 2 3 pick straight, curve and switch, 4 takes up, U undoes, C clears, N next, H suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing runs away: a loose end is only marked until you fix it.", "No luck: every floor has a solver-checked answer.",
               "Every floor is open from the start."],
}


def _track(work):
    return {(r, c): (kind, turn) for r, c, kind, turn in work["track"]}


def _pack(pieces):
    return {"track": [[r, c, kind, turn] for (r, c), (kind, turn) in sorted(pieces.items())]}


def _ends(pieces):
    return {cell: track.mask(piece) for cell, piece in pieces.items()}


def _left(level, pieces):
    used = [kind for kind, _ in pieces.values()]
    return {kind: level["stock"][kind] - used.count(kind) for kind in KINDS}


def start(level):
    return {"track": []}


def solved(level, work):
    pieces = _track(work)
    loose, joins, reached = track.analyse(level["map"], _ends(pieces))
    return (not loose and all(n == 1 for n in joins.values()) and set(track.find(level["map"], "F")) <= reached
            and min(_left(level, pieces).values()) >= 0)


def score(level, work):
    return len(work["track"])


def par(level):
    return len(level["solution"])


def score_words(level, work):
    return "%d piece%s laid. The shortest line takes %d." % (len(work["track"]), "" if len(work["track"]) == 1 else "s", par(level))


def _fit(level, pieces, cell, kind):
    """The turn of a fresh piece that meets the most track and terminals beside it."""
    def meets(turn):
        ends, count = track.SHAPES[kind][turn], 0
        for side, other, back in track.neighbours(level["map"], cell):
            there = level["map"][other[0]][other[1]] in "FL"
            joined = other in pieces and track.mask(pieces[other]) & back
            if there or joined:
                count += 2 if joined and ends & side else 1 if ends & side else -1 if joined else 0
        return count
    return max(range(len(track.SHAPES[kind])), key=lambda t: (meets(t), -t))


def move(level, work, request):
    what, r, c, floor = request.get("do"), request.get("r"), request.get("c"), level["map"]
    if what not in ("lay", "lift") or type(r) is not int or type(c) is not int or not (0 <= r < len(floor) and 0 <= c < len(floor[0])):
        return None, "There is no such move."
    pieces, cell = _track(work), (r, c)
    if floor[r][c] != ".":
        return None, {"#": "That is solid rock.", "F": "That is a face. Lay the track beside it.", "L": "That is the lift. Lay the track beside it."}[floor[r][c]]
    if what == "lift":
        if cell not in pieces:
            return None, "There is no track there."
        del pieces[cell]
        return _pack(pieces), "Track taken up."
    kind = request.get("kind")
    if kind not in KINDS:
        return None, "There is no such piece."
    if cell in pieces and pieces[cell][0] == kind:
        pieces[cell] = (kind, (pieces[cell][1] + 1) % len(track.SHAPES[kind]))
        return _pack(pieces), "Turned."
    if _left(level, pieces)[kind] < 1:
        return None, "The yard has no %s left. Take one up first." % kind
    pieces.pop(cell, None)
    pieces[cell] = (kind, _fit(level, pieces, cell, kind))
    return _pack(pieces), "Laid a %s." % kind


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"track"} or not isinstance(data["track"], list) or len(data["track"]) > 64:
        return None
    floor, pieces = level["map"], {}
    for p in data["track"]:
        if not isinstance(p, list) or len(p) != 4 or p[2] not in KINDS or not all(type(v) is int for v in (p[0], p[1], p[3])):
            return None
        r, c, kind, turn = p
        if not (0 <= r < len(floor) and 0 <= c < len(floor[0])) or floor[r][c] != "." or (r, c) in pieces or not 0 <= turn < len(track.SHAPES[kind]):
            return None
        pieces[(r, c)] = (kind, turn)
    if min(_left(level, pieces).values()) < 0:
        return None
    return _pack(pieces)


def answer(level, work):
    return _pack({(r, c): (kind, turn) for r, c, kind, turn in level["solution"]})


def _at(cell):
    return "row %d, column %d" % (cell[0] + 1, cell[1] + 1)


def _sides(ends):
    words = [w for bit, w in ((track.N, "north"), (track.E, "east"), (track.S, "south"), (track.W, "west")) if ends & bit]
    return ", ".join(words[:-1]) + " and " + words[-1]


def hint(level, work):
    pieces, route = _track(work), _track(answer(level, work))
    whole = "A shortest line: %s." % "; ".join("%s at %s joining %s" % (route[p][0], _at(p), _sides(track.mask(route[p]))) for p in sorted(route))
    spare = sorted(p for p in pieces if p not in route)
    if spare:
        return {"nudge": "Some of your track is off the shortest line I know.", "hint": "Take up the track at %s." % _at(spare[0]), "answer": whole,
                "marks": {"cells": [list(spare[0])]}}
    wrong = sorted(p for p in route if pieces.get(p) != route[p])
    if not wrong:
        return {"nudge": "The line is whole.", "hint": "Nothing more is needed.", "answer": whole, "marks": {}}
    cell = wrong[0]
    return {"nudge": "Look at row %d, column %d." % (cell[0] + 1, cell[1] + 1),
            "hint": "A %s goes there, joining %s." % (route[cell][0], _sides(track.mask(route[cell]))), "answer": whole, "marks": {"cells": [list(cell)]}}


def status(level, work):
    pieces = _track(work)
    loose, joins, reached = track.analyse(level["map"], _ends(pieces))
    if solved(level, work):
        return "The carts are rolling."
    faces = track.find(level["map"], "F")
    crowded = sum(1 for n in joins.values() if n > 1)
    words = "%d of %d faces reach the lift. %d loose end%s." % (sum(1 for f in faces if f in reached), len(faces), len(loose), "" if len(loose) == 1 else "s")
    return words + (" A face or the lift has two tracks; it takes one." if crowded else "")


def board(level, work, marks):
    floor, pieces = level["map"], _track(work)
    loose, _, reached = track.analyse(floor, _ends(pieces))
    faces = track.find(floor, "F")
    cells = []
    for r, row in enumerate(floor):
        line = []
        for c, ch in enumerate(row):
            cell = {"kind": {"#": "rock", "F": "face", "L": "lift", ".": "floor"}[ch]}
            if ch == "F":
                cell["name"] = "ABC"[faces.index((r, c))]
                cell["reached"] = (r, c) in reached
            if (r, c) in pieces:
                cell.update(kind="track", piece=pieces[(r, c)][0], ends=track.mask(pieces[(r, c)]), sides=_sides(track.mask(pieces[(r, c)])),
                            loose=sorted(side for at, side in loose if at == (r, c)), reached=(r, c) in reached)
            line.append(cell)
        cells.append(line)
    return {"rows": len(floor), "cols": len(floor[0]), "cells": cells, "left": _left(level, pieces), "done": solved(level, work), "marks": marks}
