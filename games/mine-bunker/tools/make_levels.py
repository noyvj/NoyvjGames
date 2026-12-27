"""Write levels.py: seeded locks, each kept only when its solver finds one answer. Run from the game folder: python3 tools/make_levels.py."""

import json
import random
import sys
from itertools import permutations
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
import locks  # noqa: E402

THINGS = ["lamp", "key", "wheel", "pick", "bell", "rope"]

# (section, blurb, [(id, name, reward, kind, settings)])
CHAPTERS = [
    ("Pump Gallery", "Keep the water out. Open all five to unlock the pump specialisation.", [
        ("a1", "Sluice Door", "Valve wheel", "code", (4, 3)), ("a2", "Gasket Store", "Gasket crate", "order", 3),
        ("a3", "Float Room", "Float switch", "lamps", (4, 4, 2)), ("a4", "Gauge Lock", "Pressure gauge", "sequence", "add"),
        ("a5", "Sump Hatch", "Sump pump", "code", (5, 3))]),
    ("Seed Store", "Seed kept cold and dry. Open all five to unlock the growing specialisation.", [
        ("b1", "Cool Door", "Bean jars", "code", (5, 3)), ("b2", "Jar Aisle", "Grain bins", "order", 4),
        ("b3", "Dry Room", "Drying racks", "lamps", (5, 5, 2)), ("b4", "Ledger Hatch", "Planting ledger", "sequence", "grow"),
        ("b5", "Root Cellar", "Tuber boxes", "order", 4)]),
    ("Lamp Works", "Light for the whole town. Open all five to unlock the lighting specialisation.", [
        ("c1", "Wick Door", "Wick spools", "code", (5, 4)), ("c2", "Glass Shelf", "Lamp glass", "order", 4),
        ("c3", "Switch Hall", "Switch gear", "lamps", (5, 5, 3)), ("c4", "Dynamo Lock", "Old dynamo", "sequence", "weave"),
        ("c5", "Filament Vault", "Filament case", "lamps", (6, 6, 3))]),
    ("Map Room", "Where the old surveys lie. Open all five to unlock the surveying specialisation.", [
        ("d1", "Compass Door", "Brass compass", "code", (6, 4)), ("d2", "Chart Racks", "Chart tubes", "order", 5),
        ("d3", "Relay Board", "Signal relay", "lamps", (6, 6, 3)), ("d4", "Survey Lock", "Survey chain", "sequence", "times"),
        ("d5", "Theodolite Case", "Theodolite", "sequence", "times")]),
    ("Infirmary", "Cots and clean cloth. Open all five to unlock the healing specialisation.", [
        ("e1", "Ward Door", "Folded cots", "code", (6, 4)), ("e2", "Herb Cabinet", "Herb drawers", "order", 5),
        ("e3", "Steriliser", "Boiling kettle", "lamps", (7, 6, 3)), ("e4", "Dose Lock", "Measuring spoons", "sequence", "sum"),
        ("e5", "Quiet Room", "Warm blankets", "code", (6, 4))]),
    ("Deep Archive", "The last doors. Open all five to unlock the archive specialisation.", [
        ("f1", "Iron Portal", "Founders' book", "code", (7, 4)), ("f2", "Card Index", "Index cards", "order", 6),
        ("f3", "Master Board", "Master switch", "lamps", (8, 7, 4)), ("f4", "Cipher Lock", "Cipher wheel", "sequence", "sum"),
        ("f5", "Last Door", "Town charter", "order", 6)]),
]


def make_code(rng, settings):
    symbols, slots = settings
    secret = list(rng.sample(range(symbols), slots))
    pool = [list(p) for p in permutations(range(symbols), slots) if list(p) != secret]
    rng.shuffle(pool)
    clues = []
    for attempt in pool:
        place, other = locks.feedback(secret, attempt)
        if place == slots:
            continue
        clue = {"code": attempt, "place": place, "other": other}
        if len(locks.codes(symbols, slots, clues + [clue], limit=1000)) < len(locks.codes(symbols, slots, clues, limit=1000)):
            clues.append(clue)
        if len(locks.codes(symbols, slots, clues)) == 1:
            break
    for clue in list(clues):
        rest = [c for c in clues if c is not clue]
        if len(locks.codes(symbols, slots, rest)) == 1:
            clues = rest
    if len(clues) > 6 or len(clues) < 2:
        return None
    return {"symbols": symbols, "slots": slots, "clues": clues, "solution": secret}


def make_order(rng, n):
    things = rng.sample(THINGS, n)
    secret = list(range(n))
    rng.shuffle(secret)
    if secret == list(range(n)):
        return None
    pool = []
    for a in range(n):
        pool += [["end", a], ["at", a, secret.index(a)]]
        for b in range(n):
            if a != b:
                pool += [["left", a, b], ["beside", a, b], ["apart", a, b], ["between", a, b]]
    pool = [c for c in pool if locks.holds(secret, c) and not (c[0] in ("beside", "apart", "between") and c[1] > c[2])]
    rng.shuffle(pool)
    pool.sort(key=lambda c: c[0] == "at")               # a fixed place only when nothing else will do
    clues = []
    for clue in pool:
        if len(locks.orders(n, clues + [clue], limit=1000)) < len(locks.orders(n, clues, limit=1000)):
            clues.append(clue)
        if len(locks.orders(n, clues)) == 1:
            break
    for clue in list(clues):
        rest = [c for c in clues if c is not clue]
        if len(locks.orders(n, rest)) == 1:
            clues = rest
    return {"items": things, "clues": clues, "solution": secret}


def make_lamps(rng, settings):
    lamps, count, presses = settings
    levers = []
    while len(levers) < count:
        mask = sum(1 << i for i in rng.sample(range(lamps), rng.choice([2, 2, 3])))
        if mask not in levers:
            levers.append(mask)
    start = (1 << lamps) - 1
    for i in rng.sample(range(count), presses):
        start ^= levers[i]
    best = locks.fewest_levers(start, levers, lamps)
    if len(best) != presses:
        return None
    return {"lamps": lamps, "levers": levers, "start": start, "solution": best}


def make_sequence(rng, family):
    a = rng.randrange(1, 12)
    if family == "add":
        d = rng.randrange(3, 13)
        seq = [a + d * i for i in range(8)]
    elif family == "grow":
        d, dd = rng.randrange(1, 6), rng.randrange(1, 5)
        seq = [a]
        for i in range(7):
            seq.append(seq[-1] + d + dd * i)
    elif family == "weave":
        b, p, q = rng.randrange(20, 60), rng.randrange(2, 9), rng.randrange(-4, 0)
        seq = [a + p * (i // 2) if i % 2 == 0 else b + q * (i // 2) for i in range(8)]
    elif family == "times":
        k, m, a = rng.choice([2, 2, 3]), rng.choice([-1, 1, 2, 3]), rng.randrange(1, 5)
        seq = [a]
        while len(seq) < 7:
            seq.append(seq[-1] * k + m)
    else:
        c = rng.choice([0, 1, 2, -1])
        seq = [a % 5 + 1, a % 7 + 2]
        while len(seq) < 8:
            seq.append(seq[-1] + seq[-2] + c)
    shown, rest = seq[:5 if family == "times" else 6], seq[5 if family == "times" else 6:][:2]
    if min(seq[:len(shown) + 2]) < 0 or max(shown + rest) > 999 or locks.continuations(shown) != {tuple(rest)}:
        return None
    return {"terms": shown, "family": family, "solution": rest}


MAKERS = {"code": make_code, "order": make_order, "lamps": make_lamps, "sequence": make_sequence}


def main():
    out = ['"""Sealed Doors\' locks. Generated by tools/make_levels.py: do not edit by hand. Every lock has one answer ("solution")."""', "", "CHAPTERS = ["]
    for n_chapter, (title, blurb, doors) in enumerate(CHAPTERS):
        out.append('    {"title": %s, "blurb": %s, "levels": [' % (json.dumps(title), json.dumps(blurb)))
        for n, (lid, name, reward, kind, settings) in enumerate(doors):
            rng = random.Random(1000 * n_chapter + 7 * n + 3)
            lock = None
            while lock is None:
                lock = MAKERS[kind](rng, settings)
            print(lid, kind, file=sys.stderr)
            out.append('        {"id": %s, "name": %s, "reward": %s, "kind": %s,' % (json.dumps(lid), json.dumps(name), json.dumps(reward), json.dumps(kind)))
            out.append('         %s},' % ",\n         ".join("%s: %s" % (json.dumps(k), json.dumps(v)) for k, v in lock.items()))
        out.append("    ]},")
    out.append("]")
    (GAME / "levels.py").write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
