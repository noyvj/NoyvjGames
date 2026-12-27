"""Write levels.py. A frame has `walls` and `plates` (rectangles [left, top, right, bottom] on a grid of points), `holes` (points where two or more
pieces lie on one another), `limit` (rivets in the tin) and `answer` (a smallest set of holes that holds every plate, found by trying every set from
the smallest up). A frame is kept only when few of the sets of that size work. Run from the game folder: python3 tools/make_levels.py."""

import json
import random
import sys
from itertools import combinations
from math import comb
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))

COLS = 7
# (title, blurb, rows, slack, [(id, name, reward, plates, rivets wanted)])
CHAPTERS = [
    ("First brackets", "Two or three plates against the wall.", 6, 2, [
        ("a1", "Shelf Bracket", "Shelf bracket", 2, 3), ("a2", "Sign Arm", "Sign arm", 2, 3), ("a3", "Lamp Crane", "Lamp crane", 3, 5),
        ("a4", "Pot Rail", "Pot rail", 3, 5), ("a5", "Roof Strut", "Roof strut", 3, 5)]),
    ("Leaning on each other", "Plates that only hold because their neighbours do.", 7, 1, [
        ("b1", "Gate Brace", "Gate brace", 3, 5), ("b2", "Well Head", "Well head", 3, 5), ("b3", "Ladder Hook", "Ladder hook", 4, 6),
        ("b4", "Loft Hoist", "Loft hoist", 4, 6), ("b5", "Bell Frame", "Bell frame", 4, 6)]),
    ("Stacked plates", "Some holes go through three pieces at once, and one rivet there does the work of two.", 7, 1, [
        ("c1", "Weather Mast", "Weather mast", 4, 5), ("c2", "Crane Jib", "Crane jib", 4, 5), ("c3", "Forge Hood", "Forge hood", 5, 7),
        ("c4", "Cart Bed", "Cart bed", 5, 7), ("c5", "Mill Frame", "Mill frame", 5, 7)]),
    ("Great frames", "Wide work with many plates.", 7, 1, [
        ("d1", "Bridge Truss", "Bridge truss", 5, 8), ("d2", "Watch Tower", "Watch tower", 5, 8), ("d3", "Great Gate", "Great gate", 6, 9),
        ("d4", "Water Wheel Seat", "Wheel seat", 6, 9), ("d5", "Hall Girder", "Hall girder", 6, 9)]),
]


def plate(rng, rows):
    long, short = rng.randint(2, 4), rng.choice((0, 1, 1))
    w, h = (long, short) if rng.random() < 0.55 else (short, long)
    x, y = rng.randint(0, COLS - 1 - w), rng.randint(0, rows - 1 - h)
    return [x, y, x + w, y + h]


def candidate(rng, rules, rows, n, triple):
    wall = rng.choice((
        [[0, 0, 0, rows - 1]], [[0, rows - 1, COLS - 1, rows - 1]], [[0, 0, COLS - 1, 0]],
        [[0, 0, 0, 1], [0, rows - 2, 0, rows - 1]], [[0, rows - 1, 1, rows - 1], [COLS - 2, rows - 1, COLS - 1, rows - 1]],
    ))
    plates = []
    for _ in range(200):
        if len(plates) == n:
            break
        p = plate(rng, rows)
        points = {(x, y) for x in range(p[0], p[2] + 1) for y in range(p[1], p[3] + 1)}
        others = wall + plates
        touch = {q for q in points if any(rules.inside(r, q) for r in others)}
        same = any(rules.inside(q, (p[0], p[1])) and rules.inside(q, (p[2], p[3])) for q in others) or any(
            rules.inside(p, (q[0], q[1])) and rules.inside(p, (q[2], q[3])) for q in plates)
        if len(touch) >= 2 and len(points - touch) >= 1 and not same:
            plates.append(p)
    if len(plates) < n:
        return None
    level = {"walls": wall, "plates": plates}
    shared = [(x, y) for y in range(rows) for x in range(COLS) if len(rules.bodies(level, (x, y))) >= 2]
    groups = {}
    for q in shared:
        groups.setdefault(tuple(rules.bodies(level, q)), []).append(q)
    holes = []
    for group in groups.values():
        holes += rng.sample(group, min(len(group), rng.choice((1, 2, 2, 3))))
    if not n + 2 <= len(holes) <= 16:
        return None
    threes = [q for q in holes if len(rules.bodies(level, q)) >= 3]
    if triple and not threes:
        return None
    level["holes"] = [list(q) for q in sorted(holes, key=lambda q: (q[1], q[0]))]
    return level


def trimmed(level):
    """The same frame moved to the top-left corner, so there is no empty margin to draw."""
    rects = level["walls"] + level["plates"]
    dx, dy = min(r[0] for r in rects), min(r[1] for r in rects)
    level["walls"] = [[a - dx, b - dy, c - dx, d - dy] for a, b, c, d in level["walls"]]
    level["plates"] = [[a - dx, b - dy, c - dx, d - dy] for a, b, c, d in level["plates"]]
    level["holes"] = [[x - dx, y - dy] for x, y in level["holes"]]
    return level


def make(rng, rules, rows, slack, n, want, kind, index):
    for _ in range(200000):
        level = candidate(rng, rules, rows, n, kind == 2)
        if level is None or not rules.stiff(level, range(len(level["holes"]))):
            continue
        size = len(level["holes"])
        if size < want + 3 or comb(size, want) > 20000:
            continue
        if rules.fewest(level, want - 1) is not None:
            continue
        good = [c for c in combinations(range(size), want) if rules.stiff(level, c)]
        if not good or len(good) / comb(size, want) > (0.2 if n <= 2 else 0.08):
            continue
        answer = list(good[0])
        if kind == 2 and not any(len(rules.bodies(level, level["holes"][i])) >= 3 for i in answer):
            continue
        level.update(limit=want + slack, answer=answer)
        return trimmed(level)
    raise SystemExit("no frame found %d %d" % (n, want))


def main():
    (GAME / "levels.py").write_text("CHAPTERS = []\n", encoding="utf-8")
    import rules  # noqa: PLC0415 -- needs a levels module to import
    rng = random.Random(1283)
    lines = ['"""Rivet Hold\'s frames. Generated by tools/make_levels.py: do not edit by hand. The fields are explained there."""', "", "CHAPTERS = ["]
    for kind, (title, blurb, rows, slack, frames) in enumerate(CHAPTERS):
        lines.append('    {"title": %s, "blurb": %s, "levels": [' % (json.dumps(title), json.dumps(blurb)))
        for index, (lid, name, reward, n, want) in enumerate(frames):
            level = make(rng, rules, rows, slack, n, want, kind, index)
            print(lid, len(level["holes"]), level["answer"], flush=True)
            lines.append('        {"id": %s, "name": %s, "reward": %s,' % (json.dumps(lid), json.dumps(name), json.dumps(reward)))
            lines.append('         "walls": %s,' % json.dumps(level["walls"]))
            lines.append('         "plates": %s,' % json.dumps(level["plates"]))
            lines.append('         "holes": %s,' % json.dumps(level["holes"]))
            lines.append('         "limit": %d, "answer": %s},' % (level["limit"], json.dumps(level["answer"])))
        lines.append("    ]},")
    lines.append("]")
    (GAME / "levels.py").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
