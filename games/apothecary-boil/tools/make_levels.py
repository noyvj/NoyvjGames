"""Write levels.py. A pot has `start` and `target` ladles, `floor` (the scorch line) and `rim`, `no_repeat`, `steps` ({"name", "kind": "take" / "half" /
"add", "n", "uses": a number or null for any}) and `answer`: a shortest list of steps, found by breadth-first search. A pot is kept only when the
obvious way (always the biggest drop that does not pass the target) fails or is longer. Run from the game folder: python3 tools/make_levels.py."""

import json
import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))

TAKE_NAMES = {1: "Steam gently", 2: "Simmer", 3: "Low boil", 4: "Boil", 5: "Hard boil", 6: "Lid off", 7: "Rolling boil", 8: "Roaring fire",
              9: "Bellows", 11: "Forge heat"}
# (title, blurb, [(id, name, reward)], kind)
CHAPTERS = [
    ("Steady flame", "Plain steps that each boil away a fixed amount.", "plain",
     [("a1", "Bone Broth", "Broth bottle"), ("a2", "Root Stock", "Stock bottle"), ("a3", "Apple Syrup", "Syrup bottle"),
      ("a4", "Lamp Glue", "Glue pot"), ("a5", "Berry Sauce", "Sauce bottle")]),
    ("Rolling boil", "A great flame halves the pot, but only an even one.", "half",
     [("b1", "Sorrel's Pine Water", "Pine bottle"), ("b2", "Onion Gravy", "Gravy bottle"), ("b3", "Plum Butter", "Butter crock"),
      ("b4", "Fitch's Solder Soup", "Odd bottle"), ("b5", "Honey Reduction", "Honey jar")]),
    ("Top it up", "You may add water, though not often.", "add",
     [("c1", "Salt Pan", "Salt crock"), ("c2", "Night Cordial", "Cordial bottle"), ("c3", "Dye Bath", "Dye flask"),
      ("c4", "Odile's Flask", "Miner's flask"), ("c5", "Long Stew", "Stew crock")]),
    ("Keep stirring", "No step twice running, and every step runs out.", "stir",
     [("d1", "Candle Wax", "Wax tin"), ("d2", "Winter Jam", "Jam jar"), ("d3", "Ink Liquor", "Ink bottle"),
      ("d4", "Healer's Balm", "Balm pot"), ("d5", "The Great Stock", "Great bottle")]),
]


def take(n, uses=None):
    return {"name": TAKE_NAMES[n], "kind": "take", "n": n, "uses": uses}


def greedy_steps(rules, level):
    done = []
    while len(done) < rules.LONGEST:
        amount = rules.replay(level, done)[-1]
        if amount == level["target"] and done:
            return len(done)
        drops = [(amount - rules.change(level["steps"][i], amount), i) for i in range(len(level["steps"]))
                 if not rules.refusal(level, done, amount, i)]
        drops = [(d, i) for d, i in drops if d > 0 and amount - d >= level["target"]]
        if not drops:
            return None
        done.append(max(drops)[1])
    return None


def candidate(rng, kind, index):
    hard = index  # 0..4
    if kind == "plain":
        sizes = sorted(rng.sample((2, 3, 4, 5, 6, 7, 9, 11), 3))
        steps = [take(n) for n in sizes]
        start, floor, rim, no_repeat = rng.randint(20 + 4 * hard, 30 + 6 * hard), 1, 60, False
    elif kind == "half":
        sizes = sorted(rng.sample((1, 2, 3, 5, 7), 2))
        steps = [take(n) for n in sizes] + [{"name": "Reduce by half", "kind": "half", "n": 0, "uses": None if hard < 2 else 2}]
        start, floor, rim, no_repeat = rng.randint(30 + 6 * hard, 46 + 10 * hard), 2, 100, False
    elif kind == "add":
        sizes = sorted(rng.sample((3, 5, 7, 8, 11), 2))
        add = rng.choice((2, 3, 4, 6))
        steps = [take(n) for n in sizes] + [{"name": "Reduce by half", "kind": "half", "n": 0, "uses": 3},
                                            {"name": "Top up", "kind": "add", "n": add, "uses": 2 + hard // 2}]
        start, floor, rim, no_repeat = rng.randint(20 + 4 * hard, 40 + 6 * hard), 3, 0, False
        rim = start + rng.randint(2, 8)
    else:
        sizes = sorted(rng.sample((1, 2, 3, 4, 5, 7, 9), 3))
        steps = [take(n, 2 + hard // 2 + rng.randint(0, 1)) for n in sizes] + [{"name": "Top up", "kind": "add", "n": rng.choice((2, 4, 6)), "uses": 2}]
        start, floor, rim, no_repeat = rng.randint(28 + 4 * hard, 40 + 6 * hard), 2, 0, True
        rim = start + 4
    target = rng.randint(floor, max(floor + 1, start // 3))
    return {"start": start, "target": target, "floor": floor, "rim": rim, "no_repeat": no_repeat, "steps": steps}


WANT = {"plain": (3, 4, 4, 5, 6), "half": (4, 4, 5, 6, 7), "add": (4, 5, 6, 6, 7), "stir": (5, 6, 7, 8, 9)}


def make(rng, rules, kind, index):
    want = WANT[kind][index]
    for _ in range(200000):
        level = candidate(rng, kind, index)
        answer = rules.shortest(level)
        if answer is None or len(answer) != want:
            continue
        kinds = {level["steps"][i]["kind"] for i in answer}
        if (kind == "half" and "half" not in kinds) or (kind == "add" and "add" not in kinds) or len(set(answer)) < 2:
            continue
        greedy = greedy_steps(rules, level)
        if greedy is not None and greedy <= len(answer) and not (kind == "plain" and index < 2):
            continue
        level["answer"] = answer
        return level
    raise SystemExit("no pot found for %s %d" % (kind, index))


def main():
    (GAME / "levels.py").write_text("CHAPTERS = []\n", encoding="utf-8")
    import rules  # noqa: PLC0415 -- needs a levels module to import
    rng = random.Random(5231)
    lines = ['"""Boil Down\'s pots. Generated by tools/make_levels.py: do not edit by hand. The fields are explained there."""', "", "CHAPTERS = ["]
    for title, blurb, kind, pots in CHAPTERS:
        lines.append('    {"title": %s, "blurb": %s, "levels": [' % (json.dumps(title), json.dumps(blurb)))
        for index, (lid, name, reward) in enumerate(pots):
            level = make(rng, rules, kind, index)
            print(lid, level["start"], level["target"], level["answer"], flush=True)
            lines.append('        {"id": %s, "name": %s, "reward": %s,' % (json.dumps(lid), json.dumps(name), json.dumps(reward)))
            lines.append('         "start": %d, "target": %d, "floor": %d, "rim": %d, "no_repeat": %s,' % (
                level["start"], level["target"], level["floor"], level["rim"], level["no_repeat"]))
            lines.append('         "steps": [')
            lines += ["             %s," % json.dumps(s).replace("null", "None") for s in level["steps"]]
            lines.append("         ],")
            lines.append('         "answer": %s},' % json.dumps(level["answer"]))
        lines.append("    ]},")
    lines.append("]")
    (GAME / "levels.py").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
