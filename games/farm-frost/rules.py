"""Frost Cloths: lay sheets over every tender plant before the frost, with as few as you can. The rules module shared/workshop_core.py drives; no DOM,
no clock, no luck.

A board is {"sheets": [[kind, turn, r, c], ...]}. The sheets and the fewest-sheet solver are frost.py."""

import frost
import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "bed", "beds"
REWARD_TITLE, REWARD_TITLE_ONE = "Beds saved", "Safe from frost"
BEST_WORDS = "with the fewest sheets"

LABELS = {
    "first_solve": "First Cloth", "five_solves": "Night Gardener", "one_chapter": "A Whole Row", "half_way": "Halfway Through Winter",
    "all_solved": "Nothing Lost to Frost", "own_hands": "Your Own Tuck", "second_opinion": "Second Opinion", "best_one": "Not a Sheet Spare",
    "best_ten": "Ten Tidy Nights", "best_all": "The Neatest Winter",
}
ABOUT = {
    "framing": "Frost is coming. Cover every tender plant before it does, and keep the laundry small. The farm is invented.",
    "how": [
        "Pick a sheet, then tap a square: its top-left corner goes there. Turn swaps wide for tall.",
        "Every plant marked tender must be under a sheet. Sheets may overlap.",
        "Canes would tear a sheet, and hardy plants taste better after frost, so neither may be covered.",
        "Tap Take off, then tap a covered square, to lift the sheet on top there.",
        "Keys: arrows move, Enter lays, 1 2 3 4 pick a sheet, T turns, 0 takes off, U undoes, C clears, N next, H suggestion.",
    ],
    "pledge": ["Nothing is timed: the frost waits for you.", "Nothing freezes while you think.", "No luck: every bed has a checked answer.",
               "Every bed is open from the start."],
}


def _sheets(work):
    return [tuple(s) for s in work["sheets"]]


def _pack(sheets):
    return {"sheets": [list(s) for s in sheets]}


def _covered(level, work):
    out = {}
    for number, sheet in enumerate(_sheets(work), 1):
        for cell in frost.cells(sheet):
            out.setdefault(cell, []).append(number)
    return out


def _left(level, sheets):
    used = [s[0] for s in sheets]
    return {kind: level["stock"][kind] - used.count(kind) for kind in level["stock"]}


def _bare(level, work):
    over = _covered(level, work)
    return [cell for cell in frost.tender(level["map"]) if cell not in over]


def start(level):
    return {"sheets": []}


def solved(level, work):
    return not _bare(level, work)


def score(level, work):
    return len(work["sheets"])


def par(level):
    return len(level["solution"])


def score_words(level, work):
    return "%d sheet%s laid. The fewest is %d." % (len(work["sheets"]), "" if len(work["sheets"]) == 1 else "s", par(level))


def move(level, work, request):
    what, r, c, plot = request.get("do"), request.get("r"), request.get("c"), level["map"]
    if what not in ("lay", "lift") or type(r) is not int or type(c) is not int or not (0 <= r < len(plot) and 0 <= c < len(plot[0])):
        return None, "There is no such move."
    sheets = _sheets(work)
    if what == "lift":
        for i in range(len(sheets) - 1, -1, -1):
            if (r, c) in frost.cells(sheets[i]):
                del sheets[i]
                return _pack(sheets), "Sheet taken off."
        return None, "No sheet there."
    kind, turn = request.get("kind"), request.get("turn", 0)
    if not isinstance(kind, str) or kind not in level["stock"] or turn not in (0, 1) or isinstance(turn, bool):
        return None, "There is no such sheet here."
    if turn not in frost.turns(kind):
        turn = 0
    if _left(level, sheets)[kind] < 1:
        return None, "No %s left. Take one off first." % frost.SHEETS[kind][0]
    h, w = frost.size(kind, turn)
    if h > len(plot) or w > len(plot[0]):
        return None, "That sheet is bigger than the bed."
    sheet = (kind, turn, min(r, len(plot) - h), min(c, len(plot[0]) - w))      # slid back inside at the edges
    if not frost.lies(plot, sheet):
        return None, "That would lie over a cane or a hardy plant."
    if sheet in sheets:
        return None, "The same sheet is there already."
    sheets.append(sheet)
    return _pack(sheets), "Laid a %s." % frost.SHEETS[kind][0]


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"sheets"} or not isinstance(data["sheets"], list) or len(data["sheets"]) > 64:
        return None
    sheets = []
    for s in data["sheets"]:
        if not isinstance(s, list) or len(s) != 4 or not isinstance(s[0], str) or s[0] not in level["stock"] or not all(type(v) is int for v in s[1:]):
            return None
        sheet = tuple(s)
        if sheet[1] not in frost.turns(sheet[0]) or sheet in sheets or not frost.lies(level["map"], sheet):
            return None
        sheets.append(sheet)
    return _pack(sheets) if min(_left(level, sheets).values()) >= 0 else None


def answer(level, work):
    return {"sheets": [list(s) for s in level["solution"]]}


def _at(cell):
    return "row %d, column %d" % (cell[0] + 1, cell[1] + 1)


def _words(sheet):
    kind, turn, r, c = sheet
    h, w = frost.size(kind, turn)
    return "a %s, %d down by %d across, with its corner at %s" % (frost.SHEETS[kind][0], h, w, _at((r, c)))


def hint(level, work):
    mine, good = _sheets(work), [tuple(s) for s in level["solution"]]
    whole = "A tidiest covering: %s." % "; ".join(_words(s) for s in good)
    spare = [s for s in mine if s not in good]
    if spare:
        cell = frost.cells(spare[-1])[0]
        return {"nudge": "One sheet is not where the tidiest covering has one.", "hint": "Take off the sheet with its corner at %s." % _at(cell),
                "answer": whole, "marks": {"cells": [list(c) for c in frost.cells(spare[-1])]}}
    waiting = [s for s in good if s not in mine]
    if not waiting:
        return {"nudge": "Every tender plant is under cover.", "hint": "Nothing more is needed.", "answer": whole, "marks": {}}
    sheet = waiting[0]
    return {"nudge": "Look near %s." % _at((sheet[2], sheet[3])), "hint": "Lay %s." % _words(sheet), "answer": whole,
            "marks": {"cells": [list(c) for c in frost.cells(sheet)]}}


def status(level, work):
    if solved(level, work):
        return "Every tender plant is under cover."
    bare, total = len(_bare(level, work)), len(frost.tender(level["map"]))
    return "%d of %d tender plants still bare." % (bare, total)


def board(level, work, marks):
    plot, sheets = level["map"], _sheets(work)
    over = _covered(level, work)
    cells = [[{"kind": {"t": "tender", "k": "hardy", "x": "cane", ".": "soil"}[ch], "sheets": over.get((r, c), [])} for c, ch in enumerate(row)]
             for r, row in enumerate(plot)]
    left = _left(level, sheets)
    tray = [{"kind": k, "name": frost.SHEETS[k][0], "h": frost.SHEETS[k][1], "w": frost.SHEETS[k][2], "left": left[k], "turns": len(frost.turns(k)) > 1}
            for k in frost.ORDER if k in level["stock"]]
    laid = [{"kind": k, "turn": t, "r": r, "c": c, "h": frost.size(k, t)[0], "w": frost.size(k, t)[1]} for k, t, r, c in sheets]
    return {"rows": len(plot), "cols": len(plot[0]), "cells": cells, "tray": tray, "laid": laid, "done": solved(level, work), "marks": marks}
