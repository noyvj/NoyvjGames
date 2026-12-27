"""Write levels.py: seeded schematics, parts screwed onto the board at random, and a tangle of wrong wires. The least-wire wiring is found by trying every
way to chain each net. Run from the game folder: python3 tools/make_levels.py."""

import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
import wiring  # noqa: E402

PREFIX = {"battery": "B", "lamp": "L", "switch": "S", "motor": "M", "buzzer": "Z", "resistor": "R", "fuse": "F", "sensor": "T"}

# (title, blurb, no crossing?, [(id, name, reward, w, h, parts, net sizes)])
CHAPTERS = [
    ("Follow the drawing", "Each line in the schematic is one net: join exactly those screws.", False, [
        ("a1", "Torch Board", "A torch board", 3, 3, ["battery", "switch", "lamp"], [2, 2, 2]),
        ("a2", "Bell Push", "A bell push board", 4, 3, ["battery", "switch", "buzzer"], [2, 2, 2]),
        ("a3", "Fused Lamp", "A fused lamp board", 4, 3, ["battery", "fuse", "switch", "lamp"], [2, 2, 2, 2]),
        ("a4", "Fan Plate", "A fan plate", 4, 4, ["battery", "switch", "resistor", "motor"], [2, 2, 2, 2])]),
    ("Shared rails", "A net may join three or four screws. Any chain through them will do, if it is short enough.", False, [
        ("b1", "Two Lamps", "A twin lamp board", 4, 4, ["battery", "lamp", "lamp"], [3, 3]),
        ("b2", "Lamp and Bell", "A porch board", 4, 4, ["battery", "switch", "lamp", "buzzer"], [2, 3, 3]),
        ("b3", "Three Ways", "A three-way board", 5, 4, ["battery", "lamp", "motor", "buzzer"], [4, 4]),
        ("b4", "Two Switches", "A two-switch board", 5, 4, ["battery", "switch", "switch", "lamp", "motor"], [3, 2, 2, 3])]),
    ("Short of wire", "Every net has many possible chains. Find the one that uses the least wire.", False, [
        ("c1", "Weather Head", "A weather head board", 5, 4, ["battery", "sensor", "lamp", "resistor", "motor"], [4, 2, 4]),
        ("c2", "Alarm Deck", "An alarm board", 5, 5, ["battery", "fuse", "sensor", "buzzer", "lamp"], [2, 2, 3, 3]),
        ("c3", "Drive Card", "A drive board", 5, 5, ["battery", "switch", "motor", "motor", "resistor"], [2, 4, 4]),
        ("c4", "Eye Board", "An eye board", 5, 5, ["battery", "sensor", "sensor", "lamp", "buzzer"], [3, 3, 4])]),
    ("No crossing", "Wires run flat here: no two may cross or lie on top of each other.", True, [
        ("d1", "Flat Card", "A flat card", 4, 4, ["battery", "switch", "lamp", "buzzer"], [2, 3, 3]),
        ("d2", "Ribbon", "A ribbon board", 5, 4, ["battery", "fuse", "lamp", "motor"], [2, 3, 3]),
        ("d3", "Slim Panel", "A slim panel", 5, 5, ["battery", "switch", "sensor", "lamp", "motor"], [2, 2, 3, 3]),
        ("d4", "Neat Loom", "A neat loom", 5, 5, ["battery", "switch", "lamp", "buzzer", "resistor"], [3, 3, 2, 2])]),
    ("The helper's boards", "The last boards go inside the helper. Flat, tidy and short.", True, [
        ("e1", "Hand Board", "The hand board", 5, 5, ["battery", "sensor", "motor", "motor", "lamp"], [4, 3, 3]),
        ("e2", "Head Board", "The head board", 5, 5, ["battery", "sensor", "sensor", "lamp", "buzzer", "resistor"], [3, 3, 2, 4]),
        ("e3", "Leg Board", "The leg board", 5, 6, ["battery", "fuse", "switch", "motor", "motor", "resistor"], [2, 2, 4, 4]),
        ("e4", "Heart Board", "The heart board", 5, 6, ["battery", "fuse", "switch", "sensor", "motor", "lamp", "buzzer"], [2, 2, 2, 4, 4])]),
]


def netlist(rng, tags, sizes):
    pins = ["%s:%d" % (t, i) for t in tags for i in (0, 1)]
    for _ in range(500):
        rng.shuffle(pins)
        nets, at = [], 0
        for size in sizes:
            nets.append(sorted(pins[at:at + size]))
            at += size
        if all(len({p.split(":")[0] for p in net}) == len(net) for net in nets):
            return nets
    return None


def layout(rng, w, h, count):
    for _ in range(500):
        used, pairs = set(), []
        for _ in range(count):
            spots = [((r, c), (r + dr, c + dc)) for r in range(h) for c in range(w) for dr, dc in ((0, 1), (1, 0))
                     if r + dr < h and c + dc < w and (r, c) not in used and (r + dr, c + dc) not in used]
            if not spots:
                break
            a, b = rng.choice(spots)
            used |= {a, b}
            pairs.append([list(a), list(b)] if rng.random() < 0.5 else [list(b), list(a)])
        if len(pairs) == count:
            return pairs
    return None


def tangle(rng, level, solution, wanted):
    pins = sorted(wiring.positions(level))
    wires = []
    for w in rng.sample(solution, max(0, len(solution) // 4)):
        wires.append(tuple(w))
    wrong = 0
    for _ in range(600):
        a, b = wiring.key(*rng.sample(pins, 2))
        if wrong >= wanted or any(a in n and b in n for n in level["nets"]):
            continue
        if wiring.can_add(level, wires, a, b) is None:
            wires.append((a, b))
            wrong += 1
    return [list(x) for x in sorted(wires)] if wrong >= 2 else None


def make(seed, w, h, types, sizes, nocross):
    rng = random.Random(seed)
    counts, tags = {}, []
    for kind in types:
        counts[kind] = counts.get(kind, 0) + 1
        tags.append("%s%d" % (PREFIX[kind], counts[kind]))
    for _ in range(4000):
        nets = netlist(rng, tags, sizes)
        places = layout(rng, w, h, len(types))
        if not nets or not places:
            continue
        level = {"w": w, "h": h, "nocross": nocross, "nets": nets, "parts": [{"tag": t, "type": k, "pins": p} for t, k, p in zip(tags, types, places)]}
        solution = wiring.shortest(level)
        if solution is None:
            continue
        where = wiring.positions(level)
        # not too sprawled, so the par is a fair target
        if wiring.total(where, solution) < len(solution) + 2:
            continue
        level["tangle"] = tangle(rng, level, solution, 2 + len(nets) // 2)
        if level["tangle"] is None:
            continue
        level["solution"] = [list(x) for x in sorted(solution)]
        return level
    raise SystemExit("no board for seed %s" % seed)


def main():
    out = ['"""Wiring Diagram\'s boards. Generated by tools/make_levels.py: do not edit by hand. "solution" is a wiring with the least wire."""', "", "CHAPTERS = ["]
    for number, (title, blurb, nocross, rows) in enumerate(CHAPTERS):
        out.append('    {"title": %r, "blurb": %r, "levels": [' % (title, blurb))
        for n, (lid, name, reward, w, h, types, sizes) in enumerate(rows):
            level = make(100 * (number + 1) + n, w, h, types, sizes, nocross)
            where = wiring.positions(level)
            print(lid, wiring.total(where, level["solution"]), file=sys.stderr)
            note = "Rewire the board to match its schematic.%s" % (" No crossing wires." if nocross else "")
            out.append("        %r," % dict({"id": lid, "name": name, "reward": reward, "note": note}, **level))
        out.append("    ]},")
    out.append("]")
    (GAME / "levels.py").write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
