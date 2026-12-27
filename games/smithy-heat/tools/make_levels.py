"""Write levels.py. A piece has `stages` ({"name", "lo", "hi": the colour window 0..7, "cool": colour steps lost after the job, 7 = quenched black}),
`budget` (coal in the bin), `fine` (null, or [colour, times]: the job may be worked above that colour only so many times) and `answer`: the colours
of a way that burns the least coal, found by trying every state. A piece is kept only when the two obvious ways (heat only as far as each job needs;
always heat to the top of the window) burn more or fail. Run from the game folder: python3 tools/make_levels.py."""

import json
import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))

# (title, blurb, kind, [(id, name, reward, [job names])])
CHAPTERS = [
    ("Nails and hooks", "Small work. Every job cools the piece by the same step.", "plain", [
        ("a1", "Door Nail", "Door nail", ["Cut the rod", "Draw the point", "Upset the head", "Flatten the head"]),
        ("a2", "Coat Hook", "Coat hook", ["Draw the tail", "Curl the tip", "Bend the arm", "Punch the hole"]),
        ("a3", "Gate Staple", "Gate staple", ["Cut the bar", "Point one end", "Point the other", "Bend it round", "True the legs"]),
        ("a4", "Kettle Hanger", "Kettle hanger", ["Draw the rod", "Curl the top", "Twist the shank", "Bend the hook", "Tidy the curl"]),
        ("a5", "Poker", "Fire poker", ["Square the bar", "Draw the point", "Bend the claw", "Twist the grip", "Close the loop"]),
    ]),
    ("Thick and thin", "A thin end cools fast; a thick middle holds its heat.", "thick", [
        ("b1", "Latch", "Gate latch", ["Spread the thumb", "Draw the bar", "Punch the pivot", "Bend the catch", "File the face"]),
        ("b2", "Ladle", "Iron ladle", ["Dish the bowl", "Draw the handle", "Thin the neck", "Bend the neck", "Curl the end"]),
        ("b3", "Wall Bracket", "Wall bracket", ["Cut the strap", "Scroll the tip", "Set the angle", "Punch the top", "Punch the foot", "Rivet the brace"]),
        ("b4", "Trivet", "Three-leg trivet", ["Bend the ring", "Weld the ring", "Draw a leg", "Draw two more", "Set the legs", "Level it"]),
        ("b5", "Horseshoe", "Lucky horseshoe", ["Draw the bar", "Turn the toe", "Turn the heels", "Fuller the groove", "Punch the holes", "Flatten it"]),
    ]),
    ("Quench and temper", "A blade goes black in the trough, then is warmed gently to take the brittleness out.", "temper", [
        ("c1", "Cold Chisel", "Cold chisel", ["Square the stock", "Draw the edge", "Upset the head", "Harden in the trough", "Temper the edge", "Polish"]),
        ("c2", "Centre Punch", "Centre punch", ["Cut the rod", "Draw the point", "Round the body", "Harden in the trough", "Temper the point", "Grind"]),
        ("c3", "Drawknife", "Drawknife", ["Draw the blade", "Bend one tang", "Bend the other", "Bevel the edge", "Harden in the trough", "Temper the blade", "Fit grips"]),
        ("c4", "Froe", "Woodcutter's froe", ["Flatten the blade", "Roll the eye", "Weld the eye", "Bevel the edge", "Harden in the trough", "Temper the blade", "Set the handle"]),
        ("c5", "Sickle", "Harvest sickle", ["Draw the blade", "Curve the blade", "Draw the tang", "Bevel the edge", "Harden in the trough", "Temper the blade", "Hone"]),
    ]),
    ("Fine steel", "Good steel grows coarse if it is heated high too often, and the coal is short.", "fine", [
        ("d1", "Awl", "Leather awl", ["Draw the blade", "Square the tang", "Set the shoulder", "Point it", "True it", "Burnish"]),
        ("d2", "Scribe", "Marking scribe", ["Cut the steel", "Draw one end", "Draw the other", "Twist the middle", "Bend the tip", "Point it", "Burnish"]),
        ("d3", "Skew Chisel", "Skew chisel", ["Forge the blade", "Draw the tang", "Set the shoulder", "Cut the skew", "Thin the edge", "Flatten", "Burnish"]),
        ("d4", "Spring", "Latch spring", ["Draw the strip", "Thin the end", "Curl the eye", "Set the bow", "Even the bow", "True the strip", "Trim", "Burnish"]),
        ("d5", "Bell Clapper", "Watch bell clapper", ["Upset the ball", "Round the ball", "Neck the shank", "Draw the shank", "Curl the eye", "Close the eye", "True it", "Burnish"]),
    ]),
]


def greedy(rules, level, high):
    done = []
    for stage in level["stages"]:
        heat = rules.replay(level, done)[0]
        order = range(stage["hi"], stage["lo"] - 1, -1) if high else range(stage["lo"], stage["hi"] + 1)
        if not high and stage["lo"] <= heat <= stage["hi"]:
            order = [heat]
        for h in order:
            if rules.replay(level, done + [h]) is not None:
                done.append(h)
                break
        else:
            return None
    return rules.replay(level, done)[1]


def job_stages(rng, kind, names):
    stages = []
    base_cool = rng.choice((1, 2))
    for name in names:
        width = rng.choice((0, 1, 1, 2))
        lo = rng.randint(2, 6 - min(width, 1))
        cool = base_cool if kind == "plain" else rng.choice((1, 1, 2, 3))
        stages.append({"name": name, "lo": lo, "hi": min(7, lo + width), "cool": cool})
    if kind == "temper":
        at = names.index("Harden in the trough")
        lo = rng.choice((3, 4, 5))
        stages[at] = {"name": names[at], "lo": lo, "hi": lo + 1, "cool": 7}
        low = rng.choice((1, 2))
        stages[at + 1] = {"name": names[at + 1], "lo": low, "hi": low + rng.choice((0, 1)), "cool": 1}
        for stage in stages[at + 2:]:
            stage["lo"], stage["hi"] = 0, rng.choice((1, 2, 3))
    elif stages[-1]["name"] == "Burnish":
        stages[-1].update(lo=rng.choice((1, 2)), hi=4)
    return stages


SLACK = {"plain": 3, "thick": 2, "temper": 2, "fine": 1}


def make(rng, rules, kind, index, names):
    for _ in range(100000):
        fine = [rng.choice((3, 4)), rng.choice((1, 2))] if kind == "fine" else None
        level = {"stages": job_stages(rng, kind, names), "budget": 10 ** 6, "fine": fine}
        found = rules.best(level)
        if found is None:
            continue
        coal, answer = found
        level["budget"] = coal + SLACK[kind]
        visits = sum(1 for i in range(len(answer)) if rules.replay(level, answer[:i + 1])[1] > (rules.replay(level, answer[:i])[1]))
        if visits < 2:
            continue
        top = dict(level, budget=10 ** 6)
        low_coal, high_coal = greedy(rules, top, False), greedy(rules, top, True)
        worse = [c is None or c > coal for c in (low_coal, high_coal)]
        if not all(worse) and not (kind == "plain" and index < 2 and any(worse)):
            continue
        if kind == "fine":
            free = rules.best(dict(level, fine=None, budget=10 ** 6))
            if free[0] >= coal and index > 1:
                continue
        level["answer"] = answer
        return level
    raise SystemExit("no piece found for %s %d" % (kind, index))


def main():
    (GAME / "levels.py").write_text("CHAPTERS = []\n", encoding="utf-8")
    import rules  # noqa: PLC0415 -- needs a levels module to import
    rng = random.Random(7411)
    lines = ['"""Colour of Heat\'s pieces. Generated by tools/make_levels.py: do not edit by hand. The fields are explained there."""', "", "CHAPTERS = ["]
    for title, blurb, kind, pieces in CHAPTERS:
        lines.append('    {"title": %s, "blurb": %s, "levels": [' % (json.dumps(title), json.dumps(blurb)))
        for index, (lid, name, reward, jobs) in enumerate(pieces):
            level = make(rng, rules, kind, index, jobs)
            print(lid, level["budget"], level["answer"], flush=True)
            lines.append('        {"id": %s, "name": %s, "reward": %s,' % (json.dumps(lid), json.dumps(name), json.dumps(reward)))
            lines.append('         "budget": %d, "fine": %s,' % (level["budget"], "None" if level["fine"] is None else json.dumps(level["fine"])))
            lines.append('         "stages": [')
            lines += ["             %s," % json.dumps(s) for s in level["stages"]]
            lines.append("         ],")
            lines.append('         "answer": %s},' % json.dumps(level["answer"]))
        lines.append("    ]},")
    lines.append("]")
    (GAME / "levels.py").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
