"""Write levels.py: seeded racks and tools, rules that hold in one hanging, and the choice with the fewest answers.
Run from the game folder: python3 tools/make_levels.py"""

import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
import rack  # noqa: E402

# name -> (use, shape, flags)
KIT = {
    "Knife": ("cut", "one", ""), "Chisel": ("cut", "two", "D"), "Hatchet": ("cut", "two", "H"), "Hand saw": ("cut", "three", "D"),
    "Bow saw": ("cut", "ell", ""), "Mallet": ("strike", "two", "D"), "Sledge": ("strike", "three", "H"), "Claw hammer": ("strike", "ell", "D"),
    "Wedge": ("strike", "one", "H"), "Chalk line": ("measure", "one", "D"), "Plumb bob": ("measure", "two", ""), "Long rule": ("measure", "three", ""),
    "Try square": ("measure", "ell", "D"), "Glue pot": ("join", "one", ""), "Auger": ("join", "two", ""), "Clamp": ("join", "ell", ""),
    "Tool chest": ("join", "block", "H"), "Peg bag": ("join", "one", "D"), "Drawknife": ("cut", "three", ""), "Level": ("measure", "two", "D"),
}
# (title, blurb, rows, cols, tools (low, high), uses, rule kinds, blocked hooks, [(id, name, reward)])
CHAPTERS = [
    ("A small rack", "Hang everything up, keeping tools of one use together.", 3, 4, (4, 5), 2, ["together"], 0, [
        ("a1", "Nail by the Door", "Sharp knife"), ("a2", "Apprentice's Corner", "True chisel"), ("a3", "Bench End", "Sound mallet"),
        ("a4", "Under the Stair", "Straight rule"), ("a5", "Lantern Shelf", "Warm glue pot")]),
    ("Heavy things low", "A heavy tool high up is a sore foot waiting. Keep them on the bottom row.", 4, 4, (5, 6), 3, ["together", "low"], 0, [
        ("b1", "Stable Wall", "Keen hatchet"), ("b2", "Cart Shed", "Iron sledge"), ("b3", "Smoke Room", "Clean saw"),
        ("b4", "Back Porch", "Tight clamp"), ("b5", "Cellar Wall", "Oiled auger")]),
    ("Keep them apart", "Some tools do not belong side by side.", 4, 5, (6, 7), 3, ["together", "low", "apart"], 1, [
        ("c1", "Mill Wall", "Sharp bow saw"), ("c2", "Forge Side", "Hard wedge"), ("c3", "Boat Bay", "Dry chalk line"),
        ("c4", "Weaving Room", "True plumb bob"), ("c5", "Kiln Door", "Full peg bag")]),
    ("The master's rack", "Daily tools at hand height, round the old brackets, everything in its place.", 5, 5, (7, 8), 4,
     ["together", "low", "apart", "reach"], 2, [
        ("d1", "North Wall", "Fine drawknife"), ("d2", "South Wall", "Level level"), ("d3", "Gallery", "Claw hammer"),
        ("d4", "Loft Wall", "Master's chest"), ("d5", "The Builder's Own", "Builder's square")]),
]
CAP = 400


def attempt(rng, rows, cols, amount, uses, kinds, hooks):
    chosen_uses = rng.sample(sorted(rack.USES), uses)
    count = rng.randint(*amount)
    names = [rng.choice([n for n, t in KIT.items() if t[0] == use]) for use in chosen_uses for _ in range(1)]
    pool = [n for n, t in KIT.items() if t[0] in chosen_uses and n not in names]
    names += rng.sample(pool, count - len(names))
    names.sort(key=lambda n: (KIT[n][0], n))
    cells = sum(len(rack.SHAPES[KIT[n][1]]) for n in names)
    if not 0.55 <= cells / (rows * cols - hooks) <= 0.92:
        return None
    every = [(r, c) for r in range(rows) for c in range(cols)]
    level = {"rows": rows, "cols": cols, "blocked": sorted(list(s) for s in rng.sample(every, hooks)),
             "tools": [[n, KIT[n][0], KIT[n][1], KIT[n][2]] for n in names], "rules": []}
    taken, placed = set(), {}
    for i in sorted(range(count), key=lambda i: -len(rack.SHAPES[level["tools"][i][2]])):
        options = [s for s in rack.spots(level, i) if not set(s) & taken]
        if "low" in kinds:
            options = [s for s in options if rack.fits_rule(level, ["low"], i, s)]
        if "reach" in kinds:
            options = [s for s in options if rack.fits_rule(level, ["reach"], i, s)]
        near = [s for s in options if any(rack.touching(s, c) for j, c in placed.items() if level["tools"][j][1] == level["tools"][i][1])]
        options = near or options
        if not options:
            return None
        placed[i] = rng.choice(options)
        taken |= set(placed[i])
    for kind in kinds:
        if kind == "apart":
            pairs = [(a, b) for a in chosen_uses for b in chosen_uses if a < b and rack.rule_met(level, ["apart", a, b], placed)]
            if not pairs:
                return None
            level["rules"].append(["apart", *rng.choice(pairs)])
        else:
            level["rules"].append([kind])
    if not all(rack.rule_met(level, rule, placed) for rule in level["rules"]):
        return None
    return level, placed, chosen_uses


def wishes(level, uses):
    out = [["top"]] + [["column", c] for c in range(level["cols"])] + [["sides", u] for u in uses]
    out += [["apart", a, b] for a in uses for b in uses if a < b and ["apart", a, b] not in level["rules"]]
    return out


def pick_wish(rng, level, answers, uses):
    """A wish some answers grant and most do not."""
    scored = []
    for wish in wishes(level, uses):
        met = [a for a in answers if rack.rule_met(level, wish, a)]
        if met and len(met) < len(answers):
            scored.append((len(met) / len(answers), rng.random(), wish, met[0]))
    return min(scored)[2:] if scored else (None, None)


def main():
    out = ['"""Tool Tidy\'s racks. Generated by tools/make_levels.py: do not edit by hand."""', "", "CHAPTERS = ["]
    for title, blurb, rows, cols, amount, uses, kinds, hooks, levels in CHAPTERS:
        out.append('    {"title": "%s", "blurb": "%s", "levels": [' % (title, blurb))
        for level_id, name, reward in levels:
            rng = random.Random("toolrack-" + level_id)
            best, best_count, tried = None, None, 0
            while tried < 90:
                made = attempt(rng, rows, cols, amount, uses, kinds, hooks)
                if made is None:
                    continue
                level, _, chosen = made
                answers = rack.solve(level, limit=CAP)
                if len(answers) < 2:
                    continue
                wish, answer = pick_wish(rng, level, answers, chosen)
                if wish is None:
                    continue
                tried += 1
                if best_count is None or len(answers) < best_count:
                    best, best_count = (level, wish, answer), len(answers)
            level, wish, answer = best
            print(level_id, len(level["tools"]), "tools, answers", best_count, "wish", wish, file=sys.stderr)
            out.append('        {"id": "%s", "name": "%s", "reward": "%s",' % (level_id, name, reward.replace("'", "\\'")))
            out.append('         "rows": %d, "cols": %d, "blocked": %r,' % (level["rows"], level["cols"], level["blocked"]))
            out.append('         "tools": %r,' % (level["tools"],))
            out.append('         "rules": %r, "wish": %r,' % (level["rules"], wish))
            out.append('         "answer": %r},' % ([sorted(list(s) for s in answer[i]) for i in range(len(level["tools"]))],))
        out.append("    ]},")
    out.append("]")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    (GAME / "levels.py").write_text(main(), encoding="utf-8")
