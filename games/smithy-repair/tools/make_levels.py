"""Write levels.py. A tool has `shape` (rows of "#" and "."), `pieces` (each {"cells": [[r, c]], "edges": [[r, c, side, break]]}, sides 0 up, 1 right,
2 down, 3 left) and `answer` (the placements [fragment, turn, row, column] of the one mend). The shape is cut (seeded) into fragments, each cut edge
given a break, strangers are added to the bin, the fragments are turned about, and the tool is kept only when exactly one mend exists (every
arrangement is tried). Run from the game folder: python3 tools/make_levels.py."""

import json
import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))

SIDES = ((-1, 0), (0, 1), (1, 0), (0, -1))
# (title, blurb, kinds of break, [(id, name, reward, shape, fragments, strangers)])
CHAPTERS = [
    ("Single breaks", "Small tools, few pieces, nothing from anywhere else.", "ZSW", [
        ("a1", "Claw Hammer", "Claw hammer", "##.##|#####|..#..|..#..|..#..", 3, 0),
        ("a2", "Garden Trowel", "Garden trowel", ".#.|###|###|.#.|.#.|###", 4, 0),
        ("a3", "Hand Hoe", "Hand hoe", "#####|#####|...##|...##|...##", 4, 0),
        ("a4", "Mason's Pick", "Mason's pick", "######|######|..##..|..##..|..##..", 4, 0),
        ("a5", "Old Key", "Old key", "###...|#.#...|######|###.##", 4, 0),
    ]),
    ("A stranger in the bin", "One fragment came from another tool.", "ZSWN", [
        ("b1", "Toasting Fork", "Toasting fork", "#.#.#|#.#.#|#####|.###.|..#..|.###.", 4, 1),
        ("b2", "Bow Shears", "Bow shears", "#...#|##.##|.###.|..##.|.##.#|##..#", 5, 1),
        ("b3", "Horse Shoe", "Horse shoe", ".#####.|###.###|##...##|##...##|##...##", 5, 1),
        ("b4", "Felling Axe", "Felling axe", "####.|#####|#####|..##.|..##.|..##.", 5, 1),
        ("b5", "Hay Sickle", "Hay sickle", ".####.|######|##..##|....##|...###|...##.", 5, 1),
    ]),
    ("A muddled bin", "Two strangers, and more breaks to tell apart.", "ZSWN", [
        ("c1", "Iron Spade", "Iron spade", ".###.|.#.#.|..#..|..#..|#####|#####|.###.", 5, 2),
        ("c2", "Smith's Tongs", "Smith's tongs", "##...##|##...##|.##.##.|..###..|..###..|.##.##.|##...##", 6, 2),
        ("c3", "Small Anchor", "Small anchor", "..###..|..###..|...#...|#..#..#|##.#.##|#######|.#####.", 6, 2),
        ("c4", "Bench Anvil", "Bench anvil", "######.|#######|..####.|..###..|.#####.|#######", 6, 2),
        ("c5", "Bellows", "Hand bellows", "..##...|..##...|.####..|######.|######.|.####..|..##...", 6, 2),
    ]),
    ("The great mends", "Big tools in many pieces.", "ZSWN", [
        ("d1", "Two-man Saw", "Two-man saw", "##...##|##...##|#######|#######|#######|#.#.#.#", 7, 2),
        ("d2", "Wheel Brace", "Wheel brace", "..###..|.#####.|##.#.##|#######|##.#.##|.###...|..###..", 7, 2),
        ("d3", "Great Sledge", "Great sledge", "#######|#######|#######|..###..|..###..|..###..|..###..", 8, 3),
        ("d4", "Plough Iron", "Plough iron", "#......|###....|#####..|#######|.######|...####|....###", 8, 3),
        ("d5", "Bell Frame", "Bell frame", "#######|##.#.##|##.#.##|##...##|##.#.##|#######|##...##", 8, 3),
    ]),
]


def near(p):
    return [(p[0] + a, p[1] + b) for a, b in SIDES]


def cut(rng, shape, parts):
    """Cut the shape into `parts` connected fragments of at least two squares, or None."""
    owner = {}
    for i, seed in enumerate(rng.sample(sorted(shape), parts)):
        owner[seed] = i
    size = [1] * parts
    while len(owner) < len(shape):
        edge = [(size[owner[p]], rng.random(), q, owner[p]) for p in sorted(owner) for q in near(p) if q in shape and q not in owner]
        if not edge:
            return None
        _, _, q, i = min(edge)
        owner[q] = i
        size[i] += 1
    biggest = max(3, len(shape) // parts + 2)
    return owner if min(size) >= 2 and max(size) <= biggest else None


def as_piece(cells, kinds_at):
    top, left = min(r for r, _ in cells), min(c for _, c in cells)
    return {"cells": sorted([r - top, c - left] for r, c in cells),
            "edges": sorted([r - top, c - left, d, kind] for (r, c, d), kind in kinds_at.items())}


def candidate(rng, rows, parts, strangers, breaks):
    shape = {(r, c) for r, row in enumerate(rows) for c, ch in enumerate(row) if ch == "#"}
    owner = cut(rng, shape, parts)
    if owner is None:
        return None
    seam = {}
    for p in sorted(shape):
        for d, q in ((1, near(p)[1]), (2, near(p)[2])):
            if q in shape and owner[p] != owner[q]:
                kind = rng.choice(breaks)
                seam[(p[0], p[1], d)] = kind
                seam[(q[0], q[1], (d + 2) % 4)] = kind
    pieces = []
    for i in range(parts):
        cells = [p for p in shape if owner[p] == i]
        pieces.append(as_piece(cells, {k: v for k, v in seam.items() if owner[k[:2]] == i}))
    for _ in range(strangers):
        model = rng.choice(pieces[:parts])
        cells = [tuple(c) for c in model["cells"]]
        kinds = {(r, c, d): rng.choice(breaks) for r, c, d, _ in model["edges"]}       # the same outline, other breaks
        pieces.append(as_piece(cells, kinds))
    return {"shape": rows, "pieces": pieces}


def make(rng, rules, rows, parts, strangers, breaks):
    for _ in range(40000):
        level = candidate(rng, rows, parts, strangers, breaks)
        if level is None:
            continue
        order = list(range(len(level["pieces"])))
        rng.shuffle(order)
        level["pieces"] = [level["pieces"][i] for i in order]
        for i, piece in enumerate(level["pieces"]):             # turn each fragment about, so they do not lie the right way up
            cells, edges = rules.turned(piece, rng.randrange(4))
            level["pieces"][i] = as_piece(cells, edges)
        ways = rules.mends(level, 2)
        if len(ways) == 1:
            level["answer"] = ways[0]
            return level
    raise SystemExit("no mend found for %s" % rows)


def main():
    (GAME / "levels.py").write_text("CHAPTERS = []\n", encoding="utf-8")
    import rules  # noqa: PLC0415 -- needs a levels module to import
    rng = random.Random(8821)
    lines = ['"""Mend the Tool\'s tools. Generated by tools/make_levels.py: do not edit by hand. The fields are explained there."""', "", "CHAPTERS = ["]
    for title, blurb, breaks, tools in CHAPTERS:
        lines.append('    {"title": %s, "blurb": %s, "levels": [' % (json.dumps(title), json.dumps(blurb)))
        for lid, name, reward, shape, parts, strangers in tools:
            level = make(rng, rules, shape.split("|"), parts, strangers, breaks)
            print(lid, name, len(level["pieces"]), flush=True)
            lines.append('        {"id": %s, "name": %s, "reward": %s,' % (json.dumps(lid), json.dumps(name), json.dumps(reward)))
            lines.append('         "shape": %s,' % json.dumps(level["shape"]))
            lines.append('         "pieces": [')
            lines += ["             %s," % json.dumps(p) for p in level["pieces"]]
            lines.append("         ],")
            lines.append('         "answer": %s},' % json.dumps(level["answer"]))
        lines.append("    ]},")
    lines.append("]")
    (GAME / "levels.py").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
