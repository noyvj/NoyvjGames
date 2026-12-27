"""Write levels.py: seeded larders, each built from a shelving that works (jars.py). Run from the game folder: python3 tools/make_levels.py."""

import json
import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
import jars  # noqa: E402

FILLINGS = ["Plum jam", "Pickled beets", "Honey", "Pear butter", "Green tomato", "Onion relish", "Apple sauce", "Damson cheese", "Bramble jelly",
            "Sauerkraut", "Cherry syrup", "Rhubarb", "Marrow chutney", "Lemon curd", "Nettle pesto", "Quince paste", "Gooseberry", "Dill pickles",
            "Hazel butter", "Mint sauce"]

# (title, blurb, shelves (headroom, width, depth), jars, wide crocks, weeks, [(id, name, reward)])
CHAPTERS = [
    ("Two shelves", "Jars in front, jars behind. Think about which you need first.", [(3, 3, 2), (3, 3, 2)], 9, 0, 5,
     [("a1", "First Batch", "Plum jars"), ("a2", "Sunday Shelf", "Beet jars"), ("a3", "Honey Corner", "Honey jars"),
      ("a4", "Cool Cupboard", "Pear jars"), ("a5", "Stair Nook", "Relish jars")]),
    ("Low shelf", "One shelf has little headroom.", [(3, 4, 2), (2, 4, 2)], 12, 0, 6,
     [("b1", "Under the Beam", "Apple jars"), ("b2", "Window Ledge", "Damson jars"), ("b3", "Flour Shelf", "Bramble jars"),
      ("b4", "Back Kitchen", "Kraut crocks"), ("b5", "Winter Rack", "Cherry jars")]),
    ("Big crocks", "Wide crocks take two spaces.", [(3, 4, 2), (2, 4, 2)], 11, 3, 6,
     [("c1", "Crock Stand", "Chutney crocks"), ("c2", "Stone Floor", "Curd jars"), ("c3", "Salt Barrel", "Pesto jars"),
      ("c4", "Cellar Steps", "Quince jars"), ("c5", "Cider Room", "Gooseberry jars")]),
    ("Deep cupboard", "Three rows deep, on shelves of different heights.", [(3, 3, 3), (2, 3, 3)], 14, 2, 8,
     [("d1", "The Long Winter", "Pickle jars"), ("d2", "Feast Store", "Feast jars"), ("d3", "Gift Shelf", "Gift jars"),
      ("d4", "Trader's Order", "Trade jars"), ("d5", "The Full Larder", "Larder jars")]),
]


def make(seed, shelves, n_jars, wide, weeks):
    rng = random.Random(seed)
    shelves = [{"h": h, "w": w, "d": d} for h, w, d in shelves]
    best, best_fails, seen = None, -1, 0
    for _ in range(4000):
        if seen >= 25:
            break
        names = rng.sample(FILLINGS, n_jars)
        taken, chosen, ok = set(), [], True
        for i in range(n_jars):
            width = 2 if i < wide else 1
            spots = [(s, d, c) for s, sh in enumerate(shelves) for d in range(sh["d"]) for c in range(sh["w"] - width + 1)
                     if not any((s, d, c + k) in taken for k in range(width))]
            if not spots:
                ok = False
                break
            s, d, c = rng.choice(spots)
            taken |= {(s, d, c + k) for k in range(width)}
            chosen.append([s, d, c])
        if not ok:
            continue
        # front rows first: each jar takes a height and week that the jars already in front of it allow
        info = [None] * n_jars
        for i in sorted(range(n_jars), key=lambda j: (chosen[j][1], rng.random())):
            s, d, c = chosen[i]
            width = 2 if i < wide else 1
            options = []
            for h in range(1, shelves[s]["h"] + 1):
                for week in range(1, weeks + 1):
                    jar = {"name": names[i], "h": h, "w": width, "week": week}
                    trial = {"shelves": shelves, "jars": [jar if k == i else info[k] for k in range(n_jars)]}
                    if not any(info[k] and jars.blocks(trial, k, chosen[k], i, chosen[i]) for k in range(n_jars)):
                        options.append(jar)
            if not options:
                break
            info[i] = rng.choice(options)
        if any(j is None for j in info):
            continue
        level = {"shelves": shelves, "jars": info}
        if any(jars.clash(level, a, chosen[a], b, chosen[b]) for a in range(n_jars) for b in range(a + 1, n_jars)):
            continue
        heights = [j["h"] for j in info]
        if heights.count(max(heights)) > n_jars * 0.6 or min(heights) > 1:
            continue
        # it must matter: standing the jars in shelf order without thinking should fail
        fails = 0
        for trial in range(100):
            at = {}
            for jar in rng.sample(range(n_jars), n_jars):
                free = [p for p in jars.places(level, jar) if not any(set(jars.squares(level, jar, p)) & set(jars.squares(level, o, q)) for o, q in at.items())]
                if not free:
                    break
                at[jar] = rng.choice(free)
            if len(at) < n_jars or any(jars.blocks(level, a, at[a], b, at[b]) for a in at for b in at if a != b):
                fails += 1
        if jars.solve(level, budget=20000) is None:
            continue
        seen += 1
        if fails > best_fails:                  # keep the fussiest of a couple of dozen
            best, best_fails = (level, chosen), fails
    if best:
        return best
    raise SystemExit("no larder for seed %s" % seed)


def main():
    out = ['"""Pantry Shelves\' larders. Generated by tools/make_levels.py: do not edit by hand.', "",
           '"shelves" (headroom, spaces across, rows deep), "jars" (height, width, week wanted) and "solution" [shelf, depth, column] for each jar."""',
           "", "CHAPTERS = ["]
    for n_chapter, (title, blurb, shelves, n_jars, wide, weeks, names) in enumerate(CHAPTERS):
        out.append('    {"title": %s, "blurb": %s, "levels": [' % (json.dumps(title), json.dumps(blurb)))
        for n, (lid, name, reward) in enumerate(names):
            level, chosen = make(100 * n_chapter + n + 13, shelves, n_jars, wide, weeks)
            print(lid, file=sys.stderr)
            note = "Jars to shelve: %d." % n_jars
            out.append('        {"id": %s, "name": %s, "reward": %s, "note": %s,' % (json.dumps(lid), json.dumps(name), json.dumps(reward), json.dumps(note)))
            out.append('         "shelves": %s,' % json.dumps(level["shelves"]))
            out.append('         "jars": [%s],' % ",\n                  ".join(json.dumps(j) for j in level["jars"]))
            out.append('         "solution": %s},' % json.dumps(chosen))
        out.append("    ]},")
    out.append("]")
    (GAME / "levels.py").write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
