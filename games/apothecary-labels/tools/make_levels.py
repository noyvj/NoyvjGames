"""Write levels.py. A shelf has `jars` ({"colour", "smell"}, numbered from the left), `herbs` ({"name", "use"}), `clues` (see deduce.py) and `home`
(the herb in each jar). Clues are added until one labelling is left, then every clue that is not needed is taken out, so each one matters.
Run from the game folder: python3 tools/make_levels.py."""

import json
import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
import deduce  # noqa: E402

HERBS = [("snapleaf", "flavouring flatbread"), ("duskthistle", "keeping moths off wool"), ("moorbell", "dyeing ribbons"), ("tinroot", "scenting lamp oil"),
         ("emberwort", "thickening soup"), ("sallowsprig", "polishing brass"), ("quillmoss", "mixing ledger ink"), ("cloudleaf", "stuffing cushions"),
         ("hushberry", "sweetening porridge"), ("brindlecap", "wrapping cheese"), ("larkseed", "feeding the hens"), ("frostfern", "smoking fish")]
COLOURS = ["amber", "grey", "russet", "cream", "green", "blue", "black"]
SMELLS = ["pepper", "rain", "honey", "smoke", "apples", "hay", "pine"]
# (title, blurb, jars, clue kinds, share of herbs named by use, [(id, name, reward)])
CHAPTERS = [
    ("The window sill", "Four jars and plain notes.", 4, ("colour", "smell", "left", "next"), 0.0,
     [("a1", "Sill by the Stove", "Sill shelf"), ("a2", "Sill by the Door", "Door shelf"), ("a3", "The Blue Corner", "Corner shelf"),
      ("a4", "Under the Lamp", "Lamp shelf"), ("a5", "Wenna's First Row", "First row")]),
    ("The kitchen rack", "Five jars; some notes say what is not so.", 5,
     ("colour", "smell", "left", "next", "not_colour", "not_smell", "end"), 0.2,
     [("b1", "Rack Above the Pot", "Pot rack"), ("b2", "Rack by the Sink", "Sink rack"), ("b3", "The Long Hook", "Hook rack"),
      ("b4", "Bram's Mended Rack", "Mended rack"), ("b5", "The Drying Rack", "Drying rack")]),
    ("The cellar", "Six jars, and herbs named by their uses.", 6,
     ("colour", "smell", "left", "next", "not_colour", "not_smell", "end", "inner", "apart"), 0.5,
     [("c1", "Cool Stone Shelf", "Stone shelf"), ("c2", "Behind the Barrels", "Barrel shelf"), ("c3", "The Damp Wall", "Wall shelf"),
      ("c4", "Odile's Lantern Shelf", "Lantern shelf"), ("c5", "The Lowest Step", "Step shelf")]),
    ("The old cupboard", "Seven jars from the people who lived here before.", 7,
     ("colour", "smell", "left", "next", "not_colour", "not_smell", "end", "inner", "apart"), 0.7,
     [("d1", "Left Door", "Left cupboard"), ("d2", "Right Door", "Right cupboard"), ("d3", "The Hidden Drawer", "Drawer"),
      ("d4", "Teasel's Listed Shelf", "Listed shelf"), ("d5", "The Whole Cupboard", "Great cupboard")]),
]
WEIGHT = {"colour": 0.35, "smell": 0.35, "not_colour": 1.0, "not_smell": 1.0, "end": 0.8, "inner": 0.6, "left": 1.4, "next": 1.3, "apart": 0.8}


def pool(level, kinds, rng, by_use):
    n = len(level["jars"])
    refs = [["u" if rng.random() < by_use else "n", i] for i in range(n)]
    out = []
    for kind in kinds:
        for i in range(n):
            if kind in deduce.SINGLE:
                key = kind.replace("not_", "")
                for value in sorted({j[key] for j in level["jars"]}):
                    out.append([kind, refs[i], value])
            elif kind in deduce.ENDS:
                out.append([kind, refs[i]])
            else:
                out += [[kind, refs[i], refs[j]] for j in range(n) if i != j and (kind == "left" or i < j)]
    return [c for c in out if deduce.holds(level, level["home"], c)]


def make(rng, n, kinds, by_use):
    for _ in range(400):
        herbs = [{"name": a, "use": b} for a, b in rng.sample(HERBS, n)]
        colours, smells = rng.sample(COLOURS, n - 2), rng.sample(SMELLS, n - 1)
        jars = [{"colour": rng.choice(colours), "smell": rng.choice(smells)} for _ in range(n)]
        if len({(j["colour"], j["smell"]) for j in jars}) != n:
            continue
        home = list(range(n))
        rng.shuffle(home)
        level = {"herbs": herbs, "jars": jars, "home": home}
        clues = pool(level, kinds, rng, by_use)
        clues.sort(key=lambda c: rng.random() / WEIGHT[c[0]])
        import itertools  # noqa: PLC0415
        left = [list(p) for p in itertools.permutations(range(n))]
        chosen = []
        for clue in clues:
            if len(left) == 1:
                break
            kept = [p for p in left if deduce.holds(level, p, clue)]
            if len(kept) < len(left):
                chosen.append(clue)
                left = kept
        if len(left) != 1:
            continue
        for clue in sorted(chosen, key=lambda c: (WEIGHT[c[0]], rng.random())):
            rest = [c for c in chosen if c is not clue]
            if len(deduce.solutions(level, rest)) == 1:
                chosen = rest
        direct = sum(c[0] in ("colour", "smell") for c in chosen)
        if direct > n // 2 or not n - 1 <= len(chosen) <= n + 3 or not any(c[0] in deduce.PAIR for c in chosen):
            continue
        if by_use and not any(r[0] == "u" for c in chosen for r in c[1:] if isinstance(r, list)):
            continue
        rng.shuffle(chosen)
        level["clues"] = chosen
        return level
    raise SystemExit("no shelf found")


def main():
    rng = random.Random(4127)
    lines = ['"""Shelf Labels\' shelves. Generated by tools/make_levels.py: do not edit by hand. The fields are explained there."""', "", "CHAPTERS = ["]
    for title, blurb, n, kinds, by_use, shelves in CHAPTERS:
        lines.append('    {"title": %s, "blurb": %s, "levels": [' % (json.dumps(title), json.dumps(blurb)))
        for lid, name, reward in shelves:
            level = make(rng, n, kinds, by_use)
            print(lid, len(level["clues"]), flush=True)
            lines.append('        {"id": %s, "name": %s, "reward": %s,' % (json.dumps(lid), json.dumps(name), json.dumps(reward)))
            lines.append('         "herbs": [')
            lines += ["             %s," % json.dumps(h) for h in level["herbs"]]
            lines.append("         ],")
            lines.append('         "jars": [')
            lines += ["             %s," % json.dumps(j) for j in level["jars"]]
            lines.append("         ],")
            lines.append('         "home": %s,' % json.dumps(level["home"]))
            lines.append('         "clues": [')
            lines += ["             %s," % json.dumps(c) for c in level["clues"]]
            lines.append("         ]},")
        lines.append("    ]},")
    lines.append("]")
    (GAME / "levels.py").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
