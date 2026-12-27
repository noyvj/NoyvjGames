"""Write levels.py. A night has `people` ({"name", "x", "y", "kind"} on a small grid), `talks` ([a, b]: a tells b), `rumours` (juiciest first), `clues`
(see spread.py) and `home` (the starter of each rumour). Clues are added until one answer is left, then every clue that is not needed is taken out. No
clue is about a starter. Run from the game folder: python3 tools/make_levels.py."""

import itertools
import json
import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
import spread  # noqa: E402

NAMES = ["Odo", "Wren", "Bram", "Cass", "Tilly", "Marn", "Hob", "Ivy", "Nettle", "Sorrel", "Pip", "Ama", "Fen", "Juno", "Rook", "Dell"]
RUMOURS = ["the cellar ghost", "the buried coins", "the mayor's wig", "the singing fish", "the secret wedding", "the walking scarecrow",
           "the lost map", "the cheese thief", "the second moon", "the giant turnip", "the locked trunk", "the talking crow"]
# (title, blurb, people, rumours, one-way share, slow, quiet, [(id, name, reward)])
CHAPTERS = [
    ("Small talk", "Two rumours, and everyone who talks also listens.", 8, 2, 0.0, 0, 0,
     [("a1", "Monday Murmurs", "Monday's tale"), ("a2", "Wash Day", "Wash-day tale"), ("a3", "After the Fair", "Fair tale"),
      ("a4", "Rainy Afternoon", "Rain tale"), ("a5", "The Long Queue", "Queue tale")]),
    ("One ear only", "Arrows: some people tell without hearing back.", 9, 2, 0.6, 0, 0,
     [("b1", "Over the Fence", "Fence tale"), ("b2", "Through the Hatch", "Hatch tale"), ("b3", "Mill Gossip", "Mill tale"),
      ("b4", "Ferry Whispers", "Ferry tale"), ("b5", "Bell Tower Talk", "Bell tale")]),
    ("Slow and quiet", "Some take their time. Some never repeat a word.", 11, 2, 0.45, 2, 1,
     [("c1", "Market Stalls", "Market tale"), ("c2", "Shearing Week", "Shearing tale"), ("c3", "The Damp Spell", "Damp tale"),
      ("c4", "Candle Night", "Candle tale"), ("c5", "Harvest Chatter", "Harvest tale")]),
    ("Three at once", "Three rumours racing each other round the room.", 12, 3, 0.4, 2, 1,
     [("d1", "Midwinter Muddle", "Midwinter tale"), ("d2", "Election Week", "Election tale"), ("d3", "The Great Thaw", "Thaw tale"),
      ("d4", "Fiddlers' Visit", "Fiddlers' tale"), ("d5", "Closing Night", "Closing tale")]),
]
WIDE, TALL = 4, 4


def crossing(edges, spot, a, b):
    """A diagonal must not cross the other diagonal of the same square."""
    (ax, ay), (bx, by) = spot[a], spot[b]
    if ax == bx or ay == by:
        return False
    other = {(ax, by), (bx, ay)}
    return any({spot[p], spot[q]} == other for p, q in edges)


def make_map(rng, n, one_way, slow, quiet):
    cells = [(x, y) for y in range(TALL) for x in range(WIDE)]
    while True:
        spot = [rng.choice(cells)]
        while len(spot) < n:
            near = [c for c in cells if c not in spot and any(abs(c[0] - s[0]) <= 1 and abs(c[1] - s[1]) <= 1 for s in spot)]
            spot.append(rng.choice(near))
        spot.sort(key=lambda c: (c[1], c[0]))
        possible = [(a, b) for a in range(n) for b in range(a + 1, n) if max(abs(spot[a][0] - spot[b][0]), abs(spot[a][1] - spot[b][1])) == 1]
        rng.shuffle(possible)
        group = list(range(n))
        edges = []
        for a, b in possible:                    # a spanning tree first, so everyone is on the map
            if group[a] != group[b] and not crossing(edges, spot, a, b):
                old, new = group[a], group[b]
                group = [new if g == old else g for g in group]
                edges.append((a, b))
        if len(set(group)) != 1:
            continue
        for a, b in possible:
            if len(edges) < n + 2 and (a, b) not in edges and not crossing(edges, spot, a, b):
                edges.append((a, b))
        talks = []
        for a, b in edges:
            if rng.random() < one_way:
                talks.append([a, b] if rng.random() < 0.5 else [b, a])
            else:
                talks += [[a, b], [b, a]]
        kinds = ["slow"] * slow + ["quiet"] * quiet + ["plain"] * (n - slow - quiet)
        rng.shuffle(kinds)
        names = rng.sample(NAMES, n)
        people = [{"name": names[i], "x": spot[i][0], "y": spot[i][1], "kind": kinds[i]} for i in range(n)]
        return people, talks


def make(rng, n, k, one_way, slow, quiet):
    for _ in range(3000):
        people, talks = make_map(rng, n, one_way, slow, quiet)
        rumours = rng.sample(RUMOURS, k)
        home = rng.sample(range(n), k)
        if any(people[p]["kind"] == "quiet" for p in home):
            continue
        level = {"people": people, "talks": talks, "rumours": rumours, "clues": [], "home": home}
        heard = spread.spread(level, home)
        reach = [sum(1 for h in heard if h and h[0] == r) for r in range(k)]
        if min(reach) < 3 or sum(h is None for h in heard) > n // 3:
            continue
        pool = []
        for p in range(n):
            if p in home:
                continue
            if heard[p] is None:
                pool.append(["none", p])
                continue
            pool += [["heard", p, heard[p][0]], ["hour", p, heard[p][1]]] + [["not", p, r] for r in range(k) if r != heard[p][0]]
        every = [list(s) for s in itertools.permutations(range(n), k)]
        spreads = [(s, spread.spread(level, s)) for s in every]
        rng.shuffle(pool)
        chosen, left = [], spreads
        while len(left) > 1 and len(chosen) < 9:
            sample = [c for c in pool if not any(c[1] == d[1] for d in chosen)]
            if not sample:
                break
            weights = {"heard": 1.0, "hour": 0.75, "not": 1.25, "none": 1.0}
            options = rng.sample(sample, min(6, len(sample)))
            best = max(options, key=lambda c: sum(not spread.keeps(h, c) for _, h in left) * weights[c[0]])
            kept = [(s, h) for s, h in left if spread.keeps(h, best)]
            if len(kept) < len(left):
                chosen.append(best)
                left = kept
            pool.remove(best)
        if len(left) != 1:
            continue
        for clue in list(chosen):
            rest = [c for c in chosen if c is not clue]
            if sum(all(spread.keeps(h, c) for c in rest) for _, h in spreads) == 1:
                chosen = rest
        if not 3 <= len(chosen) <= 7 or sum(c[0] == "hour" for c in chosen) > 2 or not any(c[0] == "heard" for c in chosen):
            continue
        rng.shuffle(chosen)
        level["clues"] = chosen
        return level
    raise SystemExit("no night found")


def main():
    rng = random.Random(6203)
    lines = ['"""Who Started It\'s nights. Generated by tools/make_levels.py: do not edit by hand. The fields are explained there."""', "", "CHAPTERS = ["]
    for title, blurb, n, k, one_way, slow, quiet, nights in CHAPTERS:
        lines.append('    {"title": %s, "blurb": %s, "levels": [' % (json.dumps(title), json.dumps(blurb)))
        for lid, name, reward in nights:
            level = make(rng, n, k, one_way, slow, quiet)
            print(lid, len(level["clues"]), flush=True)
            lines.append('        {"id": %s, "name": %s, "reward": %s,' % (json.dumps(lid), json.dumps(name), json.dumps(reward)))
            lines.append('         "people": [')
            lines += ["             %s," % json.dumps(p) for p in level["people"]]
            lines.append("         ],")
            lines.append('         "talks": %s,' % json.dumps(level["talks"]))
            lines.append('         "rumours": %s,' % json.dumps(level["rumours"]))
            lines.append('         "clues": %s,' % json.dumps(level["clues"]))
            lines.append('         "home": %s},' % json.dumps(level["home"]))
        lines.append("    ]},")
    lines.append("]")
    (GAME / "levels.py").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
