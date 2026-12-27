"""Write levels.py: seeded gardens, each with the shortest round worked out by bees.py. Run from the game folder: python3 tools/make_levels.py."""

import json
import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
import bees  # noqa: E402

# (title, blurb, size, bees, flowers, reach, hedges, pairs, limited flights, [(id, name, reward)])
CHAPTERS = [
    ("One bee", "One bee, one way through. Order is everything.", 5, 1, 8, 3, 0, 0, False,
     [("a1", "Window Herbs", "Thyme honey"), ("a2", "Small Lawn", "Clover honey"), ("a3", "Back Step", "Daisy honey"),
      ("a4", "Water Butt", "Mint honey"), ("a5", "Old Pots", "Sage honey")]),
    ("Two bees", "Share the flowers between two bees.", 5, 2, 10, 3, 3, 0, False,
     [("b1", "Twin Hives", "Apple honey"), ("b2", "Hedge Gap", "Plum honey"), ("b3", "Orchard Edge", "Pear honey"),
      ("b4", "Lavender Walk", "Lavender honey"), ("b5", "Bramble Side", "Bramble honey")]),
    ("Pollen pairs", "Some flowers wait for pollen from a partner.", 6, 2, 11, 3, 4, 2, False,
     [("c1", "Apple Pair", "Blossom honey"), ("c2", "Marrow Beds", "Marrow honey"), ("c3", "Kiwi Wall", "Kiwi honey"),
      ("c4", "Holly Path", "Holly honey"), ("c5", "Pumpkin Run", "Pumpkin honey")]),
    ("The great round", "Three bees, and each has only so many flights.", 6, 3, 12, 3, 4, 2, True,
     [("d1", "Far Meadow", "Meadow honey"), ("d2", "Heather Bank", "Heather honey"), ("d3", "Lime Avenue", "Lime honey"),
      ("d4", "Moon Garden", "Moonflower honey"), ("d5", "Whole Valley", "Valley honey")]),
]


def make(seed, size, n_bees, n_flowers, reach, hedges, n_pairs, limited):
    rng = random.Random(seed)
    for _ in range(20000):
        cells = [(r, c) for r in range(size) for c in range(size)]
        hives = rng.sample(cells, n_bees)
        at, used, flights = list(hives), set(hives), []
        share = [0] * n_bees
        for _ in range(200):
            if len(flights) == n_flowers:
                break
            bee = rng.choice([i for i in range(n_bees) if share[i] == min(share)] if rng.random() < 0.6 else list(range(n_bees)))
            a = at[bee]
            options = [b for b in cells if b not in used and (a[0] == b[0] or a[1] == b[1]) and abs(a[0] - b[0]) + abs(a[1] - b[1]) <= reach]
            if not options:
                continue
            b = rng.choice(options)
            flights.append([bee, *b])
            used.add(b)
            at[bee] = b
            share[bee] += 1
        if len(flights) < n_flowers or min(share) < 2:
            continue
        flowers = {(r, c) for _, r, c in flights}
        order = sorted(range(n_bees), key=lambda i: hives[i])          # bees are numbered by hive, row by row
        rename = {old: new for new, old in enumerate(order)}
        flights = [[rename[b], r, c] for b, r, c in flights]
        share = [share[i] for i in order]
        free = [p for p in cells if p not in used]
        rng.shuffle(free)
        walls = set()
        for p in free:
            if len(walls) == hedges:
                break
            walls.add(p)
        grid = [["."] * size for _ in range(size)]
        for r, c in walls:
            grid[r][c] = "#"
        for r, c in hives:
            grid[r][c] = "H"
        for r, c in flowers:
            grid[r][c] = "F"
        garden = ["".join(x) for x in grid]
        level = {"map": garden, "reach": reach}
        if limited:
            level["hops"] = list(share)
        pairs = []
        picks = sorted(rng.sample(range(n_flowers), n_pairs * 2)) if n_pairs else []
        rng.shuffle(picks)
        for i in range(n_pairs):
            x, y = sorted(picks[2 * i:2 * i + 2])
            pairs.append([flights[x][1:], flights[y][1:]])
        if pairs:
            level["pairs"] = pairs
        g = bees.Garden(level)
        if g.state(flights) is None:
            continue                  # a hedge or a pair spoiled the walk
        best = g.round()
        if best is None:
            continue
        # there must be ways to go wrong: at least a few dead ends near the start
        dead = 0
        for trial in range(60):
            state, path = g.start(), []
            while state[0] != g.full:
                done, pos, left = state
                options = [(bee, t) for bee, here in enumerate(pos) for t, _ in g.moves[here]
                           if not done >> t & 1 and not (left and left[bee] < 1) and not (t in g.after and not done >> g.after[t] & 1)]
                if not options:
                    dead += 1
                    break
                bee, t = rng.choice(options)
                path.append([bee, *g.flowers[t]])
                state = g.state(path)
        if dead < 30:
            continue
        if any(g.length(best) > 0 and bee_count == 0 for bee_count in [sum(1 for f in best if f[0] == i) for i in range(n_bees)]):
            continue
        return level, best
    raise SystemExit("no garden for seed %s" % seed)


def main():
    out = ['"""Bee Rounds\' gardens. Generated by tools/make_levels.py: do not edit by hand.', "",
           '"F" a flower, "H" a hive, "#" hedge; "reach" the longest flight, "hops" flights per bee, "pairs" [first, second] and "solution"',
           '[bee, row, column] of a shortest round (proved)."""', "", "CHAPTERS = ["]
    for n_chapter, (title, blurb, size, n_bees, n_flowers, reach, hedges, n_pairs, limited, names) in enumerate(CHAPTERS):
        out.append('    {"title": %s, "blurb": %s, "levels": [' % (json.dumps(title), json.dumps(blurb)))
        for n, (lid, name, reward) in enumerate(names):
            level, best = make(100 * n_chapter + n + 9, size, n_bees, n_flowers, reach, hedges, n_pairs, limited)
            print(lid, len(best), file=sys.stderr)
            note = "Flowers: %d. Reach: %d squares." % (n_flowers, reach)
            out.append('        {"id": %s, "name": %s, "reward": %s, "note": %s,' % (json.dumps(lid), json.dumps(name), json.dumps(reward), json.dumps(note)))
            for key in ("map", "reach", "hops", "pairs"):
                if key in level:
                    out.append('         "%s": %s,' % (key, json.dumps(level[key])))
            out.append('         "solution": %s},' % json.dumps(best))
        out.append("    ]},")
    out.append("]")
    (GAME / "levels.py").write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
