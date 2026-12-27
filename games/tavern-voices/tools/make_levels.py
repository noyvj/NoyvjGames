"""Write levels.py. An evening has `speakers`, `remarks` (in the order heard), `home` (the speaker of each remark) and `clues` (see talk.py). Clues are
added until one answer is left, then every clue that is not needed is taken out. Run from the game folder: python3 tools/make_levels.py."""

import itertools
import json
import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
sys.path.insert(0, str(GAME / "tools"))
import talk  # noqa: E402
from remarks import REMARKS  # noqa: E402

NAMES = ["Odo", "Wren", "Bram", "Cass", "Tilly", "Marn", "Hob", "Ivy", "Nettle", "Sorrel", "Pip", "Ama", "Fen", "Juno", "Rook", "Dell"]
# (title, blurb, speakers, features, order clue kinds, either clues wanted, [(id, name, reward)])
ALL = tuple(talk.FEATURES)
CHAPTERS = [
    ("By the stove", "Four regulars, four remarks.", 4, ALL, (), 0,
     [("a1", "A Damp Tuesday", "Tin mug"), ("a2", "Before the Stew", "Clay mug"), ("a3", "Lamps Just Lit", "Horn cup"),
      ("a4", "Boots Drying", "Blue mug"), ("a5", "Quiet Corner", "Green mug")]),
    ("The window bench", "Five regulars. Who spoke first matters now.", 5, ALL, ("before", "next"), 0,
     [("b1", "After Chores", "Pewter cup"), ("b2", "Carts in the Yard", "Carter's mug"), ("b3", "Thick Fog", "Fog-grey mug"),
      ("b4", "Pie Night", "Pie dish"), ("b5", "The Dog Wakes", "Speckled mug")]),
    ("The long bench", "Six regulars all talking.", 6, ALL, ("before", "next"), 0,
     [("c1", "Wool Money", "Wool-day tankard"), ("c2", "A Cold Snap", "Frost tankard"), ("c3", "Ferry News", "Ferry tankard"),
      ("c4", "Fiddle Missing", "Fiddler's tankard"), ("c5", "Second Round", "Round-buyer's tankard")]),
    ("The whole room", "Seven regulars, and some things you only half remember.", 7, ALL, ("before", "next"), 2,
     [("d1", "Midwinter Din", "Silver-banded tankard"), ("d2", "Harvest Crush", "Harvest tankard"), ("d3", "The Big Argument", "Cracked tankard"),
      ("d4", "Lantern Night", "Lantern tankard"), ("d5", "Closing Time", "Keeper's tankard")]),
]


def pool(level, features, orders):
    n = len(level["speakers"])
    home = level["home"]
    out = [[kind, s, f] for kind in ("always", "never") for s in range(n) for f in features]
    out += [[kind, a, b] for kind in orders for a in range(n) for b in range(n) if a != b]
    return [c for c in out if talk.holds(level, home, c)]


def weight(clue, rng):
    base = {"always": 1.5, "never": 1.3, "before": 0.9, "next": 0.7, "either": 1.0}[clue[0]]
    return rng.random() / base


def make(rng, n, features, orders, eithers):
    perms = [list(p) for p in itertools.permutations(range(n))]
    for _ in range(500):
        remarks = rng.sample(REMARKS, n)
        sets = [frozenset(talk.features(r)) for r in remarks]
        if len(set(sets)) != n:
            continue
        home = list(range(n))
        rng.shuffle(home)
        level = {"speakers": rng.sample(NAMES, n), "remarks": remarks, "home": home}
        true = pool(level, features, orders)
        extra = []
        if eithers:
            false = [c for c in [[k, s, f] for k in ("always", "never") for s in range(n) for f in features] if not talk.holds(level, home, c)]
            habits = [c for c in true if c[0] in ("always", "never")]
            while len(extra) < 12:
                a, b = rng.choice(habits), rng.choice(false)
                if a[1] != b[1]:
                    pair = [a, b]
                    rng.shuffle(pair)
                    extra.append(["either"] + pair)
        clues = sorted(true + extra, key=lambda c: weight(c, rng))
        left, chosen = perms, []
        forced = extra[:eithers]
        for clue in forced + clues:
            if len(left) == 1:
                break
            kept = [p for p in left if talk.holds(level, p, clue)]
            if len(kept) < len(left) and (clue not in chosen) and sum(c[0] in ("always", "never") and c[1] == clue[1] for c in chosen) < 2:
                chosen.append(clue)
                left = kept
        if len(left) != 1:
            continue
        for clue in sorted(chosen, key=lambda c: (c[0] == "either", rng.random())):
            rest = [c for c in chosen if c is not clue]
            if len(talk.solutions(level, rest)) == 1:
                chosen = rest
        habit = [c for c in chosen if c[0] in ("always", "never")]
        pins = sum(sum(talk.holds(level, [c[1] if i == r else None for i in range(n)], c) is True for r in range(n)) == 1 for c in habit)
        either = sum(c[0] == "either" for c in chosen)
        if pins > (2 if n < 6 else 1) or either < min(eithers, 1) or len(chosen) > n + 3 or len(habit) * 2 < len(chosen):
            continue
        if orders and not any(c[0] in ("before", "next") for c in chosen):
            continue
        if len({c[2] for c in habit}) < min(3, len(habit)):
            continue
        rng.shuffle(chosen)
        level["clues"] = chosen
        return level
    raise SystemExit("no evening found")


def main():
    rng = random.Random(7741)
    lines = ['"""Overheard at the Stove\'s evenings. Generated by tools/make_levels.py from tools/remarks.py: do not edit by hand."""', "", "CHAPTERS = ["]
    for title, blurb, n, features, orders, eithers, evenings in CHAPTERS:
        lines.append('    {"title": %s, "blurb": %s, "levels": [' % (json.dumps(title), json.dumps(blurb)))
        for lid, name, reward in evenings:
            level = make(rng, n, features, orders, eithers)
            print(lid, len(level["clues"]), flush=True)
            lines.append('        {"id": %s, "name": %s, "reward": %s,' % (json.dumps(lid), json.dumps(name), json.dumps(reward)))
            lines.append('         "speakers": %s,' % json.dumps(level["speakers"]))
            lines.append('         "remarks": [')
            lines += ["             %s," % json.dumps(r) for r in level["remarks"]]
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
