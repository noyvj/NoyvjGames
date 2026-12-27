"""Mend the Tool: put the fragments of a broken tool back together so that every break meets its own other half. Rules module for
shared/workshop_core.py; no DOM, no clock, no luck.

The tool is a shape on a square grid. A fragment covers a few squares; along its sides some edges are smooth (the tool's own outside) and some are
broken, each break being one of four kinds: Z saw-tooth, S square step, W wave, N notch. A fragment fits where its smooth edges lie on the tool's
outline, its broken edges face into the tool, and every break touching a laid fragment is the same kind on both sides. Fragments turn but never flip.

A board is {"placed": [[fragment, turn, row, column], ...]} sorted by fragment; row and column are the top-left of the turned fragment's box. A level's
fields are in tools/make_levels.py."""

import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "tool", "tools"
REWARD_TITLE, REWARD_TITLE_ONE = "The tool wall", "New tool on the wall"
SIDES = ((-1, 0), (0, 1), (1, 0), (0, -1))      # up, right, down, left
BREAKS = {"Z": "saw-tooth", "S": "step", "W": "wave", "N": "notch"}

LABELS = {
    "first_solve": "Whole Again", "five_solves": "Patient Hands", "one_chapter": "A Full Peg Row", "half_way": "Half the Wall",
    "all_solved": "Mender of the Forge", "own_hands": "By the Grain", "second_opinion": "Second Opinion", "every_chapter": "Every Bench",
    "sorter": "Not That One",
}
ABOUT = {
    "framing": "A broken tool lies in pieces, and some pieces in the bin belong to other tools. Every break has its own shape: lay the fragments so "
               "that each one meets its other half.",
    "how": [
        "Choose a fragment, turn it if you like, then tap a square of the tool that it should cover. Tap a laid fragment to lift it.",
        "Smooth edges are the tool's own outside and must lie on the outline. Broken edges must face into the tool.",
        "Where two fragments touch, both edges must be broken the same way: Z saw-tooth, S step, W wave or N notch. Fragments turn but never flip.",
        "The tool is mended when every square is covered. Some fragments may be left over: they are from something else.",
        "Keys: T turns the chosen fragment, U undoes, C clears, N goes on, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: a fragment lifts out freely.", "No luck: every tool has exactly one mend.",
               "Every tool is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _sorter(workshop):
    return sum(1 for i in workshop.solved_ids if len(workshop.by_id[i]["pieces"]) > len(workshop.by_id[i]["answer"]))


EXTRA = [("every_chapter", "Mend a tool in every chapter.", 4, _visited), ("sorter", "Mend 6 tools that had strangers in the bin.", 6, _sorter)]


def tool_cells(level):
    return {(r, c) for r, row in enumerate(level["shape"]) for c, ch in enumerate(row) if ch == "#"}


def turned(piece, turn):
    """(cells in reading order, {(row, column, side): break}) of a fragment after `turn` quarter turns clockwise, moved to the top-left corner."""
    cells = [tuple(c) for c in piece["cells"]]
    edges = {(r, c, d): kind for r, c, d, kind in piece["edges"]}
    for _ in range(turn % 4):
        height = max(r for r, _ in cells) + 1
        cells = [(c, height - 1 - r) for r, c in cells]
        edges = {(c, height - 1 - r, (d + 1) % 4): kind for (r, c, d), kind in edges.items()}
    return sorted(cells), edges


def laid(level, placed):
    """{square: (fragment, {side: break})} for a list of placements."""
    out = {}
    for i, turn, top, left in placed:
        cells, edges = turned(level["pieces"][i], turn)
        for r, c in cells:
            out[(r + top, c + left)] = (i, {d: edges[(r, c, d)] for d in range(4) if (r, c, d) in edges})
    return out


def why_not(shape, board, piece, turn, top, left):
    """Why a fragment cannot lie with its box at (top, left), or "" when it can. `shape` is the tool's squares and `board` what is laid."""
    cells, edges = turned(piece, turn)
    spots = {(r + top, c + left) for r, c in cells}
    if not spots <= shape:
        return "it would stick out of the tool"
    if spots & set(board):
        return "another fragment is in the way"
    for r, c in cells:
        for d, (dr, dc) in enumerate(SIDES):
            near = (r + top + dr, c + left + dc)
            if near in spots:
                continue
            kind = edges.get((r, c, d))
            if near not in shape:
                if kind:
                    return "a broken edge would be on the outside"
            elif not kind:
                return "a smooth edge would be inside the tool"
            elif near in board and board[near][1].get((d + 2) % 4) != kind:
                return "the breaks do not match"
    return ""


def mends(level, limit=10 ** 9):
    """Every way to cover the tool (lists of placements), up to `limit`."""
    shape = tool_cells(level)
    order = sorted(shape)
    looks = []
    for i, piece in enumerate(level["pieces"]):
        seen = set()
        for turn in range(4):
            cells, edges = turned(piece, turn)
            key = (tuple(cells), tuple(sorted(edges.items())))
            if key not in seen:
                seen.add(key)
                looks.append((i, turn, cells[0]))
    out, board, chosen = [], {}, []

    def go():
        if len(out) >= limit:
            return
        free = next((p for p in order if p not in board), None)
        if free is None:
            out.append(sorted(list(p) for p in chosen))
            return
        used = {p[0] for p in chosen}
        for i, turn, first in looks:
            if i in used:
                continue
            top, left = free[0] - first[0], free[1] - first[1]
            if top < 0 or left < 0 or why_not(shape, board, level["pieces"][i], turn, top, left):
                continue
            add = laid(level, [[i, turn, top, left]])
            board.update(add)
            chosen.append([i, turn, top, left])
            go()
            chosen.pop()
            for spot in add:
                del board[spot]

    go()
    return out


def start(level):
    return {"placed": []}


def solved(level, work):
    return set(laid(level, work["placed"])) == tool_cells(level)


def move(level, work, request):
    do, i = request.get("do"), request.get("piece")
    if do not in ("place", "lift") or type(i) is not int or not 0 <= i < len(level["pieces"]):
        return None, "There is no such fragment."
    placed = [list(p) for p in work["placed"]]
    others = [p for p in placed if p[0] != i]
    if do == "lift":
        if len(others) == len(placed):
            return None, "Fragment %d is not on the tool." % (i + 1)
        return {"placed": others}, "Fragment %d lifted." % (i + 1)
    turn, r, c = request.get("turn"), request.get("r"), request.get("c")
    if type(turn) is not int or not 0 <= turn <= 3 or type(r) is not int or type(c) is not int:
        return None, "That is not a square of the tool."
    shape, board = tool_cells(level), laid(level, others)
    cells, _ = turned(level["pieces"][i], turn)
    whys = []
    for cr, cc in cells:                # try each of the fragment's squares on the tapped one
        top, left = r - cr, c - cc
        why = why_not(shape, board, level["pieces"][i], turn, top, left) if top >= 0 and left >= 0 else "it would stick out of the tool"
        if not why:
            new = sorted(others + [[i, turn, top, left]])
            return {"placed": new}, "Fragment %d laid." % (i + 1)
        whys.append(why)
    order = ["the breaks do not match", "a smooth edge would be inside the tool", "a broken edge would be on the outside",
             "another fragment is in the way", "it would stick out of the tool"]
    return None, "Fragment %d will not sit there: %s." % (i + 1, min(whys, key=order.index))


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"placed"} or not isinstance(data["placed"], list) or len(data["placed"]) > len(level["pieces"]):
        return None
    shape, board, done = tool_cells(level), {}, []
    for item in data["placed"]:
        if not isinstance(item, list) or len(item) != 4 or not all(type(n) is int and n >= 0 for n in item):
            return None
        i, turn, top, left = item
        if i >= len(level["pieces"]) or turn > 3 or (done and i <= done[-1][0]) or why_not(shape, board, level["pieces"][i], turn, top, left):
            return None
        board.update(laid(level, [item]))
        done.append(list(item))
    return {"placed": done}


def answer(level, work):
    return {"placed": [list(p) for p in level["answer"]]}


def status(level, work):
    left = len(tool_cells(level)) - len(laid(level, work["placed"]))
    if not left:
        return "Mended. Every break has met its other half."
    return "%d square%s of the tool still to cover." % (left, "" if left == 1 else "s")


def _turn_words(turn):
    return ["as it lies", "turned once", "turned twice", "turned three times"][turn]


def _covered(level, placement):
    return sorted(laid(level, [placement]))


def hint(level, work):
    goal = {p[0]: p for p in level["answer"]}
    nudge = "Begin at the ends: a square that sticks out has three outline sides, so only a fragment with three smooth sides can go there."
    plan = "; ".join("fragment %d %s over row %d, column %d" % (i + 1, _turn_words(p[1]), _covered(level, p)[0][0] + 1, _covered(level, p)[0][1] + 1)
                     for i, p in sorted(goal.items()))
    plan = plan[0].upper() + plan[1:] + "."
    for p in work["placed"]:
        if goal.get(p[0]) is None or laid(level, [p]) != laid(level, [goal[p[0]]]):     # the breaks count, not only the squares
            return {"nudge": nudge, "hint": "Lift fragment %d: it does not belong there." % (p[0] + 1), "answer": plan, "marks": {"piece": p[0]}}
    board = laid(level, work["placed"])
    waiting = [p for p in level["answer"] if p[0] not in {q[0] for q in work["placed"]}]
    if not waiting:
        return {"nudge": nudge, "hint": "The tool is whole.", "answer": plan, "marks": {}}

    def touching(p):
        return sum(1 for r, c in _covered(level, p) for dr, dc in SIDES if (r + dr, c + dc) in board)

    best = max(waiting, key=lambda p: (touching(p), -p[0]))
    r, c = _covered(level, best)[0]
    words = "Fragment %d, %s, covers row %d, column %d." % (best[0] + 1, _turn_words(best[1]), r + 1, c + 1)
    return {"nudge": nudge, "hint": words, "answer": plan,
            "marks": {"piece": best[0], "turn": best[1], "cells": [list(s) for s in _covered(level, best)]}}


def board(level, work, marks):
    shape, on = tool_cells(level), laid(level, work["placed"])
    rows, cols = len(level["shape"]), len(level["shape"][0])
    cells = []
    for r in range(rows):
        row = []
        for c in range(cols):
            piece, edges = on.get((r, c), (None, {}))
            sides = []
            for d, (dr, dc) in enumerate(SIDES):
                near = (r + dr, c + dc)
                if piece is not None and near in on and on[near][0] == piece:
                    sides.append(None)                       # inside one fragment
                elif piece is not None:
                    sides.append(edges.get(d, ""))
                else:
                    sides.append("" if near not in shape else None)
            row.append({"tool": (r, c) in shape, "piece": None if piece is None else piece, "sides": sides})
        cells.append(row)
    placed = {p[0] for p in work["placed"]}
    pieces = []
    for i, piece in enumerate(level["pieces"]):
        looks = []
        for turn in range(4):
            squares, edges = turned(piece, turn)
            spots = set(squares)
            looks.append([{"r": r, "c": c, "sides": [None if (r + dr, c + dc) in spots else edges.get((r, c, d), "")
                                                     for d, (dr, dc) in enumerate(SIDES)]} for r, c in squares])
        pieces.append({"placed": i in placed, "looks": looks})
    return {"rows": rows, "cols": cols, "cells": cells, "pieces": pieces, "marks": marks}
