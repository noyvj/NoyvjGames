"""Lexis side room -- path panels (R4-PX-18): draw one path through a panel of signs that spells a message
the counting station can read.

A path starts at the ringed cell, ends at the double-framed cell, steps up, down, left or right, never
crosses itself and passes every dotted cell. Read in order it must be whole messages, one after another:
a thing (first part, then size), then nothing, or the sign that wants a number and its number, or one of the
two signs that stand alone. tests/test_room_paths.py proves each panel has exactly one such path.
"""

from compound import COMPONENTS, ROOTS, SIZES
from glyphs import COMPONENT_PATHS, MARKER_PATHS
from roomkit import clean_done, done_ids, mark_done, merge_done

ID, TITLE, NEEDS = "paths", "Path panels", "bridge"
BLURB = "Draw a path from the ring to the double frame that passes every dot and reads as messages."

# (rows of cells, start index, end index, dotted indices). A digit is a number sign, "." is no cell.
PANELS = (
    (("koo", "pqu", "utt"), 0, 6, (4,)),
    (("tpu", "o3m", "kun"), 6, 4, (5,)),
    (("onoq", "ukno", "toqk"), 8, 4, (11,)),
    (("kmup", "onu5", "kkum"), 0, 10, (5, 11)),
    (("uupo", "tonm", "5ppu", "ku7k"), 12, 14, (5, 10)),
    (("mu2m", "uupo", "nkuo", "pot7"), 0, 7, (4, 13)),
    (("k3to", "op2p", "uumt", "kqmu"), 0, 15, (3, 6)),
    (("outpo", "pmq2k", "uqp6n", "tkoko"), 15, 8, (10, 12)),
    (("4mtot", "qunuk", "unqto", "tmuuk"), 15, 3, (2, 8, 18)),
    (("mumon", "om2pk", "u73uu", "muqkn"), 15, 19, (0, 3, 4)),
)
IDS = tuple("panel%d" % (i + 1) for i in range(len(PANELS)))


def reads(atoms):
    """True when the atoms are one or more whole messages."""
    i, size = 0, len(atoms)
    while i < size:
        if i + 1 >= size or atoms[i] not in ROOTS or atoms[i + 1] not in SIZES:
            return False
        i += 2
        if i < size and atoms[i] == "p":
            if i + 1 >= size or not atoms[i + 1].isdigit():
                return False
            i += 2
        elif i < size and atoms[i] in ("n", "q"):
            i += 1
    return size > 0


def cells_of(panel):
    return "".join(PANELS[panel][0]), len(PANELS[panel][0][0])


def adjacent(a, b, width):
    return abs(a // width - b // width) + abs(a % width - b % width) == 1


def check(panel, path):
    """"" when the path solves the panel, else why not (never naming a meaning)."""
    rows, start, end, dots = PANELS[panel]
    cells, width = cells_of(panel)
    if not path or path[0] != start or path[-1] != end:
        return "The path has to start at the ring and finish at the double frame."
    if len(set(path)) != len(path) or any(not 0 <= i < len(cells) or cells[i] == "." for i in path):
        return "The path cannot cross itself or leave the panel."
    if not all(adjacent(a, b, width) for a, b in zip(path, path[1:])):
        return "Each step goes to a cell right beside the last one."
    if not set(dots) <= set(path):
        return "A dotted cell was left out."
    if not reads([cells[i] for i in path]):
        return "The station cannot read that as messages."
    return ""


def clean(raw):
    return clean_done(raw, IDS)


merge = merge_done


def progress(ctx):
    return len(done_ids(ctx, ID)), len(PANELS)


_PARTS = list(COMPONENTS)
_MARKS = ("p", "n", "q")


def _cell(code, index, panel):
    _rows, start, end, dots = PANELS[panel]
    cell = {"off": code == ".", "start": index == start, "end": index == end, "dot": index in dots,
            "paths": [], "marks": "", "label": "no cell"}
    if code in COMPONENT_PATHS:
        cell.update(paths=[COMPONENT_PATHS[code]], label="part %d" % (_PARTS.index(code) + 1))
    elif code in MARKER_PATHS:
        cell.update(paths=[MARKER_PATHS[code]], label="small sign %d" % (_MARKS.index(code) + 1))
    elif code.isdigit():
        marks = "0" + format(int(code), "03b")
        cell.update(marks=marks, label="number marks " + " ".join("long" if m == "1" else "short" for m in marks))
    return cell


def view(ctx):
    done = done_ids(ctx, ID)
    panels = []
    for i, key in enumerate(IDS):
        cells, width = cells_of(i)
        panels.append({"done": key in done, "width": width,
                       "cells": [_cell(c, n, i) for n, c in enumerate(cells)]})
    return {"panels": panels}


def act(ctx, op, request):
    """op "draw" {panel, path: [cell indices]} -> {panel, ok, text}."""
    panel, path = request.get("panel"), request.get("path")
    if op != "draw" or type(panel) is not int or not 0 <= panel < len(PANELS) or not isinstance(path, list):
        return None
    if any(type(i) is not int for i in path):
        return None
    why = check(panel, path)
    if not why:
        mark_done(ctx, ID, IDS[panel])
    return {"panel": panel, "ok": not why, "text": why or "The station reads it. Panel finished."}
