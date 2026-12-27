"""Write levels.py. A piece has `steps` ({"name", "at": the station}), `rules` ({"kind": before / apart / then / within / first / last, "a", "b",
"k", "why"}) and `answer`: a sound order with the fewest walks, found by trying every order. Rules are drawn (seeded) from those a hidden order keeps,
until few orders are sound, then any rule that can be dropped without letting another order through is dropped. Run from the game folder:
python3 tools/make_levels.py."""

import json
import random
import sys
from itertools import permutations
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))

FACE, HORN, VISE, TROUGH = "anvil face", "horn", "vise", "trough"
# (title, blurb, kinds, [(id, name, reward, [(job, station)] in a natural order)])
CHAPTERS = [
    ("Plain work", "Five jobs, and only rules of what comes before what.", ["before", "first", "last"], [
        ("a1", "Door Latch", "Door latch", [("Cut the bar", FACE), ("Draw the end", FACE), ("Punch the pivot", VISE), ("Curl the thumb", HORN), ("Quench", TROUGH)]),
        ("a2", "Coat Peg", "Coat peg", [("Heat the bar", FACE), ("Point the tip", FACE), ("Bend the neck", HORN), ("Punch the screw hole", VISE), ("Brush clean", VISE)]),
        ("a3", "Fire Tongs", "Fire tongs", [("Draw the reins", FACE), ("Set the boss", FACE), ("Punch the pivot", VISE), ("Rivet the halves", VISE), ("Shape the jaws", HORN)]),
        ("a4", "Hoof Pick", "Hoof pick", [("Draw the pick", FACE), ("Flatten the grip", FACE), ("Curl the grip", HORN), ("Bend the pick", HORN), ("Harden", TROUGH)]),
        ("a5", "Sign Bracket", "Sign bracket", [("Cut the strap", FACE), ("Draw the scroll", FACE), ("Turn the scroll", HORN), ("Punch the wall holes", VISE), ("Oil it", TROUGH)]),
    ]),
    ("Hot and cold", "Six jobs. Some must never follow straight on.", ["before", "apart", "first", "last"], [
        ("b1", "Chain Hook", "Chain hook", [("Upset the eye", FACE), ("Punch the eye", VISE), ("Draw the shank", FACE), ("Turn the hook", HORN), ("Set the lip", HORN), ("Quench", TROUGH)]),
        ("b2", "Pot Lifter", "Pot lifter", [("Draw the rod", FACE), ("Flatten the tip", FACE), ("Twist the middle", VISE), ("Bend the claw", HORN), ("Curl the handle", HORN), ("Brush clean", VISE)]),
        ("b3", "Gate Hinge", "Gate hinge", [("Cut the strap", FACE), ("Scarf the end", FACE), ("Roll the knuckle", HORN), ("Weld the knuckle", FACE), ("Punch the holes", VISE), ("Cool in oil", TROUGH)]),
        ("b4", "Cow Bell", "Cow bell", [("Mark the sheet", VISE), ("Cut the shape", VISE), ("Dish the sides", HORN), ("Close the seam", FACE), ("Rivet the loop", VISE), ("Braze", TROUGH)]),
        ("b5", "Boot Jack", "Boot jack", [("Draw the legs", FACE), ("Split the end", VISE), ("Spread the fork", HORN), ("Bend the foot", HORN), ("File the edges", VISE), ("Blacken", TROUGH)]),
    ]),
    ("While it glows", "Seven jobs. Some must follow at once or soon, while the heat lasts.", ["before", "apart", "then", "within"], [
        ("c1", "Ember Rake", "Ember rake", [("Draw the handle", FACE), ("Upset the end", FACE), ("Flatten the blade", FACE), ("Notch the teeth", VISE), ("Bend the neck", HORN), ("Curl the grip", HORN), ("Quench", TROUGH)]),
        ("c2", "Door Pull", "Door pull", [("Square the bar", FACE), ("Draw both ends", FACE), ("Twist the middle", VISE), ("Spread the feet", FACE), ("Punch the feet", VISE), ("Bow the grip", HORN), ("Wax it", TROUGH)]),
        ("c3", "Cleaver", "Kitchen cleaver", [("Weld the edge", FACE), ("Spread the blade", FACE), ("Draw the tang", FACE), ("Punch the hang hole", VISE), ("True the back", FACE), ("Harden", TROUGH), ("Temper", HORN)]),
        ("c4", "Lantern Hoop", "Lantern hoop", [("Draw the strip", FACE), ("Scarf both ends", FACE), ("Bend the hoop", HORN), ("Weld the hoop", FACE), ("Punch for glass", VISE), ("True the round", HORN), ("Blacken", TROUGH)]),
        ("c5", "Log Splitter", "Log splitter", [("Upset the head", FACE), ("Punch the eye", VISE), ("Drift the eye", VISE), ("Draw the edge", FACE), ("Round the poll", HORN), ("Harden", TROUGH), ("Temper", HORN)]),
    ]),
    ("The master's list", "Eight jobs and every kind of rule.", ["before", "apart", "then", "within", "first", "last"], [
        ("d1", "Bell Yoke", "Bell yoke", [("Cut the billet", FACE), ("Draw the arms", FACE), ("Punch the hanger", VISE), ("Set the shoulders", FACE), ("Turn the pins", HORN), ("Bend the crown", HORN), ("File the seats", VISE), ("Cool in oil", TROUGH)]),
        ("d2", "Sword of the Gate", "Gate sword", [("Stack the bars", VISE), ("Weld the stack", FACE), ("Draw the blade", FACE), ("Set the tang", FACE), ("Fuller the back", HORN), ("Grind the edge", VISE), ("Harden", TROUGH), ("Temper", HORN)]),
        ("d3", "Well Chain", "Well chain", [("Cut the links", FACE), ("Scarf the links", FACE), ("Bend the links", HORN), ("Thread them", VISE), ("Weld them shut", FACE), ("True each link", HORN), ("Test the pull", VISE), ("Tar it", TROUGH)]),
        ("d4", "Stove Door", "Stove door", [("Cut the plate", VISE), ("Flatten the plate", FACE), ("Draw the straps", FACE), ("Roll the knuckles", HORN), ("Punch the plate", VISE), ("Rivet the straps", VISE), ("Forge the latch", HORN), ("Blacken", TROUGH)]),
        ("d5", "The Great Key", "The great key", [("Upset the bow", FACE), ("Draw the shank", FACE), ("Punch the bow", VISE), ("Round the bow", HORN), ("Set the collar", FACE), ("Weld the bit", FACE), ("Cut the wards", VISE), ("Polish", TROUGH)]),
    ]),
]
WHY = {
    "before": ["or the iron tears", "or there is nothing to hold it by", "or the shape is lost", "or the hole closes up"],
    "apart": ["for the sudden change cracks it", "for the iron must rest in between", "or the grain splits"],
    "then": ["while it still glows", "before the weld cools", "in the same heat"],
    "within": ["while the heat lasts", "before the scale builds up", "or it must be heated twice"],
    "first": ["to start the piece true", "for everything else is measured from it"],
    "last": ["so nothing spoils the finish", "for no work may follow it"],
}


def candidates(order, kinds):
    n = len(order)
    out = []
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            a, b = order[i], order[j]
            if i < j and "before" in kinds:
                out.append({"kind": "before", "a": a, "b": b})
            if j != i + 1 and "apart" in kinds:
                out.append({"kind": "apart", "a": a, "b": b})
            if j == i + 1 and "then" in kinds:
                out.append({"kind": "then", "a": a, "b": b})
            if 1 < j - i <= 3 and "within" in kinds:
                out.append({"kind": "within", "a": a, "b": b, "k": j - i})
    if "first" in kinds:
        out.append({"kind": "first", "a": order[0]})
    if "last" in kinds:
        out.append({"kind": "last", "a": order[-1]})
    return out


def positions(n):
    """Every order of n jobs, and for each the place of every job in it."""
    out = []
    for order in permutations(range(n)):
        at = [0] * n
        for place, job in enumerate(order):
            at[job] = place
        out.append((list(order), at))
    return out


def keeping(ways, rule):
    """The (order, places) pairs that keep `rule`. The same meaning as rules.rule_state on a whole order (tests/test_order.py checks it)."""
    kind, a, b = rule["kind"], rule["a"], rule.get("b")
    if kind == "first":
        return [w for w in ways if w[1][a] == 0]
    if kind == "last":
        return [w for w in ways if w[1][a] == len(w[0]) - 1]
    if kind == "before":
        return [w for w in ways if w[1][a] < w[1][b]]
    if kind == "apart":
        return [w for w in ways if w[1][b] != w[1][a] + 1]
    if kind == "then":
        return [w for w in ways if w[1][b] == w[1][a] + 1]
    return [w for w in ways if 0 < w[1][b] - w[1][a] <= rule["k"]]


def make(rng, rules, jobs, kinds, index):
    n = len(jobs)
    every = positions(n)
    most = {0: 4, 1: 3, 2: 3, 3: 2, 4: 2}[index]
    best_pick = None
    for attempt in range(40):
        listing = list(range(n))
        rng.shuffle(listing)                     # where each job of the natural order is shown
        steps = [None] * n
        for natural, shown in enumerate(listing):
            steps[shown] = {"name": jobs[natural][0], "at": jobs[natural][1]}
        order = listing
        pool = candidates(order, kinds)
        rng.shuffle(pool)
        special = [r for r in pool if r["kind"] in ("then", "within", "apart")]
        pool = special[:3] + [r for r in pool if r not in special[:3]]
        chosen = []
        level = {"steps": steps, "rules": chosen}
        ways = every
        for rule in pool:
            if any(rule["a"] == r["a"] and rule.get("b") == r.get("b") for r in chosen):
                continue
            now = keeping(ways, rule)
            if len(now) >= len(ways):
                continue
            chosen.append(dict(rule, why=rng.choice(WHY[rule["kind"]])))
            ways = now
            if len(ways) <= most:
                break
        for rule in list(chosen):
            rest = [r for r in chosen if r is not rule]
            left = every
            for other in rest:
                left = keeping(left, other)
            if len(left) == len(ways):
                chosen.remove(rule)
        rng.shuffle(chosen)
        level["rules"] = chosen
        orders = [w[0] for w in ways]
        counts = [rules.walks(level, w) for w in orders]
        level["answer"] = min(orders, key=lambda w: rules.walks(level, w))
        spread = max(counts) - min(counts)
        used = len({r["kind"] for r in chosen} & {"then", "within", "apart"})
        value = min(spread, 2) * 3 + used * 2 - len(chosen) * 0.2
        if best_pick is None or value > best_pick[0]:
            best_pick = (value, level)
    return best_pick[1]


def main():
    (GAME / "levels.py").write_text("CHAPTERS = []\n", encoding="utf-8")
    import rules  # noqa: PLC0415 -- needs a levels module to import
    rng = random.Random(6257)
    lines = ['"""Hammer Order\'s pieces. Generated by tools/make_levels.py: do not edit by hand. The fields are explained there."""', "", "CHAPTERS = ["]
    for title, blurb, kinds, pieces in CHAPTERS:
        lines.append('    {"title": %s, "blurb": %s, "levels": [' % (json.dumps(title), json.dumps(blurb)))
        for index, (lid, name, reward, jobs) in enumerate(pieces):
            level = make(rng, rules, jobs, kinds, index)
            print(lid, len(level["rules"]), len(rules.sound(level)), rules.walks(level, level["answer"]), flush=True)
            lines.append('        {"id": %s, "name": %s, "reward": %s,' % (json.dumps(lid), json.dumps(name), json.dumps(reward)))
            lines.append('         "steps": [')
            lines += ["             %s," % json.dumps(s) for s in level["steps"]]
            lines.append("         ],")
            lines.append('         "rules": [')
            lines += ["             %s," % json.dumps(r) for r in level["rules"]]
            lines.append("         ],")
            lines.append('         "answer": %s},' % json.dumps(level["answer"]))
        lines.append("    ]},")
    lines.append("]")
    (GAME / "levels.py").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
