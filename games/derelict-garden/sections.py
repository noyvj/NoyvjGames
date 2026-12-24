"""Derelict Garden -- the 12 sections of the garden deck, read from sections_1.py .. sections_3.py into boards (see rules.py for a board's shape).

In a section's rows: "." open floor (fixtures stand here), "#" hull (nothing stands there and lamp light stops), "+" an empty bed that takes a pot,
"a".."z" a planted bed, matched in reading order to the "beds" list."""

import sections_1
import sections_2
import sections_3

PAR_SLACK = {"easy": 6, "normal": 3, "hard": 1}


def make(data):
    rows = data["rows"]
    size = len(rows)
    hull, plots, planted = set(), set(), []
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch == "#":
                hull.add(r * size + c)
            elif ch == "+":
                plots.add(r * size + c)
            elif ch != ".":
                planted.append(r * size + c)
    names = data["beds"].split()
    pots = tuple(data["pots"].split())
    answer = {cell: item for item, cells in data["answer"].items() for cell in cells}
    return {"number": data["number"], "id": "s%d" % data["number"], "name": data["name"], "size": size, "hull": hull, "plots": plots,
            "beds": dict(zip(planted, names)), "pots": pots, "plants": tuple(names) + pots, "kit": dict(data["kit"]), "answer": answer}


ALL = tuple(make(d) for part in (sections_1, sections_2, sections_3) for d in part.SECTIONS)
BY_ID = {b["id"]: b for b in ALL}
ORDER = tuple(b["id"] for b in ALL)
TOTAL = len(ALL)


def items_in(board):
    """How many fixtures and pots the section gives: the fewest placements a fresh try can take."""
    return sum(board["kit"].values()) + len(board["pots"])


def par(board, level="normal"):
    return items_in(board) + PAR_SLACK.get(level, PAR_SLACK["normal"])
