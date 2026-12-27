"""Write levels.py. Each pot has `tastes` (names), `items` ({"name", "effect": [change per taste for one spoon]}), `pairs` ([item, item, [extra per taste]]
when both are in), `target` ([low, high] per taste), `max_each` and `pot` (spoon limits) and `answer`: the one recipe with the fewest spoons.
Every possible pot is tried, so the answer is proved. Run from the game folder: python3 tools/make_levels.py."""

import itertools
import json
import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent

JARS = ["honeyreed", "ember pod", "snapleaf", "cloud salt", "duskplum", "frostcap", "tinroot", "larkseed", "moorbutter", "sunknot",
        "bramble dust", "pale onion", "glass pepper", "kettle moss", "marsh pear", "smoke nut"]
TASTES = ["sweet", "warm", "sharp", "salty", "smoky", "fresh"]
# (title, blurb, jars, tastes, pairs, max of one, fewest spoons wanted, width of a mark, [(id, name, reward)])
CHAPTERS = [
    ("Porridge and broth", "Three jars, two tastes, exact marks.", 3, 2, 0, 4, 3, 0,
     [("a1", "Bram's Porridge", "Porridge card"), ("a2", "Night Broth", "Broth card"), ("a3", "Ford Soup", "Soup card"),
      ("a4", "Morning Mash", "Mash card"), ("a5", "Cold Day Stew", "Stew card")]),
    ("Taking the edge off", "Four jars and three tastes; some jars pull a taste down.", 4, 3, 0, 4, 5, 0,
     [("b1", "Sorrel's Tea", "Tea card"), ("b2", "Sharp Pickle", "Pickle card"), ("b3", "Lamp Oil Bread", "Bread card"),
      ("b4", "Odile's Flask", "Flask card"), ("b5", "Reading Cake", "Cake card")]),
    ("Things that blend", "Five jars, and some of them blend when they meet.", 5, 3, 2, 4, 6, 0,
     [("c1", "Fitch's Gravy", "Gravy card"), ("c2", "Spring Relish", "Relish card"), ("c3", "Two-Pot Jam", "Jam card"),
      ("c4", "The Long Simmer", "Simmer card"), ("c5", "Fogday Dumplings", "Dumpling card")]),
    ("The long table", "Six jars, four tastes and a few small ranges.", 6, 4, 2, 4, 7, 1,
     [("d1", "Harvest Pie", "Pie card"), ("d2", "Wenna's Cordial", "Cordial card"), ("d3", "Solstice Loaf", "Loaf card"),
      ("d4", "The Guest Stew", "Guest card"), ("d5", "Everyone's Supper", "Supper card")]),
]


def recipes(level):
    """Every pot inside the spoon limits that lands on all the marks, fewest spoons first."""
    sys.path.insert(0, str(GAME))
    import rules                                      # noqa: PLC0415 -- levels.py must exist before rules is imported
    out = []
    for spoons in itertools.product(range(level["max_each"] + 1), repeat=len(level["items"])):
        if 0 < sum(spoons) <= level["pot"] and rules.inside(level, spoons) == len(level["tastes"]):
            out.append(list(spoons))
    return sorted(out, key=sum)


def effects(rng, n_items, n_tastes, negative):
    while True:
        out = []
        for _ in range(n_items):
            row = [0] * n_tastes
            picked = rng.sample(range(n_tastes), 1 if rng.random() < 0.35 else 2)
            for place, k in enumerate(picked):
                row[k] = rng.choice((1, 1, 2, 2, 3))
                if negative and place == 1 and rng.random() < 0.7:
                    row[k] = -rng.choice((1, 1, 2))
            out.append(row)
        if len({tuple(r) for r in out}) == n_items and all(any(r[k] > 0 for r in out) for k in range(n_tastes)):
            return out


def make(rng, n_items, n_tastes, n_pairs, max_each, fewest, width):
    for _ in range(4000):
        tastes = rng.sample(TASTES, n_tastes)
        items = [{"name": name, "effect": e} for name, e in zip(rng.sample(JARS, n_items), effects(rng, n_items, n_tastes, n_items > 3))]
        pairs = []
        for _ in range(n_pairs):
            a, b = sorted(rng.sample(range(n_items), 2))
            extra = [0] * n_tastes
            extra[rng.randrange(n_tastes)] = rng.choice((-2, -1, 1, 2, 3))
            if not any(p[0] == a and p[1] == b for p in pairs):
                pairs.append([a, b, extra])
        if len(pairs) != n_pairs:
            continue
        hidden = [0] * n_items
        used = rng.sample(range(n_items), rng.randint(2 if n_items < 5 else 3, min(n_items - 1, 4)))
        for i in used:
            hidden[i] = rng.randint(1, max_each if len(used) < 3 else 3)
        if not fewest <= sum(hidden) <= fewest + 4:
            continue
        level = {"tastes": tastes, "items": items, "pairs": pairs, "max_each": max_each, "pot": sum(hidden) + 2}
        got = [0] * n_tastes
        for item, count in zip(items, hidden):
            got = [g + v * count for g, v in zip(got, item["effect"])]
        for a, b, extra in pairs:
            if hidden[a] and hidden[b]:
                got = [g + e for g, e in zip(got, extra)]
        if any(v <= 0 for v in got):
            continue
        level["target"] = [[v, v + (width if k % 2 else 0)] for k, v in enumerate(got)]
        level["answer"] = hidden
        found = recipes_fast(level)
        if not found or sum(found[0]) < fewest or len(found) > (1 if width == 0 else 3) * 3:
            continue
        if len(found) > 1 and sum(found[1]) == sum(found[0]):
            continue
        if n_pairs and not any(found[0][a] and found[0][b] for a, b, _ in pairs):
            continue
        level["answer"] = found[0]
        level["pot"] = sum(found[0]) + 3
        return level
    raise SystemExit("no pot found")


def recipes_fast(level):
    out, n = [], len(level["tastes"])
    for spoons in itertools.product(range(level["max_each"] + 1), repeat=len(level["items"])):
        total = sum(spoons)
        if not 0 < total <= level["pot"] + 1:
            continue
        got = [sum(item["effect"][k] * c for item, c in zip(level["items"], spoons)) for k in range(n)]
        for a, b, extra in level["pairs"]:
            if spoons[a] and spoons[b]:
                got = [g + e for g, e in zip(got, extra)]
        if all(lo <= v <= hi for v, (lo, hi) in zip(got, level["target"])):
            out.append(list(spoons))
    return sorted(out, key=sum)


def main():
    rng, lines = random.Random(3109), ['"""Taste Pot\'s pots. Generated by tools/make_levels.py: do not edit by hand. The fields are explained there."""',
                                        "", "CHAPTERS = ["]
    for title, blurb, n_items, n_tastes, n_pairs, max_each, fewest, width, pots in CHAPTERS:
        lines.append('    {"title": %s, "blurb": %s, "levels": [' % (json.dumps(title), json.dumps(blurb)))
        for lid, name, reward in pots:
            level = {"id": lid, "name": name, "reward": reward}
            level.update(make(rng, n_items, n_tastes, n_pairs, max_each, fewest, width))
            print(lid, level["answer"], sum(level["answer"]), flush=True)
            lines.append('        {"id": %s, "name": %s, "reward": %s, "max_each": %d, "pot": %d,' % (
                json.dumps(lid), json.dumps(name), json.dumps(reward), level["max_each"], level["pot"]))
            lines.append('         "tastes": %s,' % json.dumps(level["tastes"]))
            lines.append('         "items": [')
            lines += ["             %s," % json.dumps(i) for i in level["items"]]
            lines.append("         ],")
            lines.append('         "pairs": %s,' % json.dumps(level["pairs"]))
            lines.append('         "target": %s, "answer": %s},' % (json.dumps(level["target"]), json.dumps(level["answer"])))
        lines.append("    ]},")
    lines.append("]")
    (GAME / "levels.py").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
