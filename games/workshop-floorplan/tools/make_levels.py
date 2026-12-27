"""Write levels.py: seeded houses, rooms laid at random, needs read off that laying, and the choice with the fewest answers.
Run from the game folder: python3 tools/make_levels.py"""

import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
import plans  # noqa: E402

ROOMS = {
    "Bedroom": [(2, 2), (2, 3)], "Kitchen": [(2, 3), (2, 2)], "Pantry": [(1, 2), (1, 1)], "Parlour": [(2, 3), (3, 3)],
    "Study": [(2, 2), (1, 3)], "Washroom": [(1, 2), (2, 2)], "Workroom": [(2, 3), (2, 4)], "Nursery": [(2, 2)],
    "Wood store": [(1, 3), (1, 2)], "Library": [(2, 3), (3, 2)], "Dining room": [(3, 3), (2, 4)], "Boot room": [(1, 2), (1, 3)],
    "Hearth": [(2, 2), (3, 2)], "Bath": [(1, 2), (2, 2)],
}
LIT = ("Bedroom", "Kitchen", "Parlour", "Study", "Nursery", "Library", "Dining room", "Hearth")

PLANS = {
    "hut": ["####", "====", "####"],
    "cabin": ["#####", "#####", "=====", "#####"],
    "house": ["######", "######", "=====#", "######", "######"],
    "tee": ["..##=##..", "..##=##..", "####=####", "####=####", "========="],
    "ell": ["###=...", "###=...", "###=###", "###=###", "===="+"==="],
    "long": ["#######", "#######", "=======", "#######", "#######"],
    "cross": ["..##=##..", "..##=##..", "#########", "=========", "#########", "..##=##..", "..##=##.."],
    "court": ["########", "########", "##====##", "##=..=##", "##====##", "########", "########"],
    "wide": ["########", "########", "####=###", "========", "###=####", "########", "########"],
    "great": ["..###=##..", "..###=##..", "##########", "##########", "==========", "##########", "##########"],
}
# (title, blurb, plans for the five, rooms (low, high), need kinds, [(id, name, reward)])
CHAPTERS = [
    ("Little huts", "Two or three rooms off one passage. Every room needs a door.", ("hut", "hut", "cabin", "cabin", "cabin"), (2, 4), (), [
        ("a1", "First Hut", "Hut"), ("a2", "Gatekeeper's Hut", "Gatehouse"), ("a3", "Charcoal Burner", "Burner's cabin"),
        ("a4", "Ferry Cabin", "Ferry house"), ("a5", "Beekeeper's Cabin", "Bee house")]),
    ("Windows", "Some rooms want daylight, or what passes for it under these trees.", ("cabin", "cabin", "house", "house", "long"), (4, 5), ("light",), [
        ("b1", "Weaver's Cottage", "Weaver's cottage"), ("b2", "Cooper's House", "Cooperage"), ("b3", "Herbalist", "Herbalist's house"),
        ("b4", "Fletcher's Row", "Fletcher's house"), ("b5", "Schoolroom", "School")]),
    ("Neighbours", "A pantry wants to be beside its kitchen.", ("house", "long", "ell", "house", "long"), (5, 6), ("light", "near"), [
        ("c1", "Baker's House", "Bakery"), ("c2", "Miller's House", "Mill house"), ("c3", "Smith's Corner", "Smithy house"),
        ("c4", "Potter's House", "Pottery"), ("c5", "Carter's Rest", "Carter's lodge")]),
    ("Quiet rooms", "Nobody sleeps next to the workroom.", ("long", "ell", "tee", "tee", "court"), (5, 7), ("light", "near", "away"), [
        ("d1", "Healer's Lodge", "Healer's lodge"), ("d2", "Scribe's House", "Scriptorium"), ("d3", "Lantern Maker", "Lantern works"),
        ("d4", "Clockmender", "Clock house"), ("d5", "Night Watch", "Watch house")]),
    ("Larger houses", "More rooms, odder shapes.", ("court", "wide", "cross", "court", "wide"), (7, 8), ("light", "near", "away"), [
        ("e1", "Inn", "Inn"), ("e2", "Guild House", "Guild house"), ("e3", "Crossroads House", "Crossroads house"),
        ("e4", "Courtyard Home", "Courtyard house"), ("e5", "Warden's House", "Warden's house")]),
    ("Great houses", "The builder's finest drawings.", ("great", "cross", "great", "wide", "great"), (8, 9), ("light", "near", "away"), [
        ("f1", "Long Hall", "Long hall"), ("f2", "Chapter House", "Chapter house"), ("f3", "Library Wing", "Library"),
        ("f4", "Elder's House", "Elder's house"), ("f5", "The Great Lodge", "Great lodge")]),
]


def outer_edges(level, squares):
    return [[r, c, side] for r, c in squares for side, (dr, dc) in plans.SIDES.items() if plans.cell(level, r + dr, c + dc) == "."]


def attempt(rng, plan, amount, kinds):
    level = {"plan": plan, "windows": [], "rooms": [], "wish": []}
    taken, placed = set(), {}
    names = []
    target = rng.randint(*amount)
    for _ in range(80):
        if len(names) == target:
            break
        name = rng.choice([n for n in ROOMS if names.count(n) < (2 if n == "Bedroom" else 1)])
        height, width = rng.choice(ROOMS[name])
        level["rooms"].append([name, height, width, []])
        index = len(level["rooms"]) - 1
        options = [s for s in plans.spots(level, index) if not set(s) & taken and plans.has_door(level, s)]
        if name in LIT and "light" in kinds:
            options = [s for s in options if outer_edges(level, s)]
        if not options:
            level["rooms"].pop()
            continue
        placed[index] = rng.choice(options)
        taken |= set(placed[index])
        names.append(name)
        level["rooms"][index][3] = [["door"]]
    if len(names) < amount[0]:
        return None
    if "light" in kinds:
        for i, room in enumerate(level["rooms"]):
            if room[0] in LIT and outer_edges(level, placed[i]):
                level["windows"].append(rng.choice(outer_edges(level, placed[i])))
                room[3].append(["light"])
    for kind, most in (("near", 3), ("away", 3)):
        if kind not in kinds:
            continue
        pairs = [(i, j) for i in placed for j in placed
                 if i < j and plans.touching(placed[i], placed[j]) == (kind == "near")]
        rng.shuffle(pairs)
        for i, j in pairs[: rng.randint(1, most)]:
            level["rooms"][i][3].append([kind, j])
    return level, placed


def wishes(level):
    out = []
    for i, room in enumerate(level["rooms"]):
        have = {tuple(n) for n in room[3]}
        if ("corner",) not in have:
            out.append([i, "corner"])
        if ("light",) not in have and level["windows"]:
            out.append([i, "light"])
        for j in range(len(level["rooms"])):
            if j > i and ("near", j) not in have and ("away", j) not in have:
                out.append([i, "near", j])
                out.append([i, "away", j])
    return out


def pick_wish(rng, level, answers):
    scored = []
    for wish in wishes(level):
        met = [a for a in answers if plans.need_met(level, wish[0], wish[1:], a)]
        if met and len(met) < len(answers):
            share = len(met) / len(answers)
            scored.append((abs(share - 0.25), rng.random(), wish, met[0]))
    return min(scored)[2:] if scored else (None, None)


def main(only=None):
    out = ['"""Floor Plan\'s houses. Generated by tools/make_levels.py: do not edit by hand."""', "", "CHAPTERS = ["]
    for title, blurb, shapes, amount, kinds, levels in CHAPTERS:
        out.append('    {"title": "%s", "blurb": "%s", "levels": [' % (title, blurb.replace('"', "'")))
        for (level_id, name, reward), shape in zip(levels, shapes):
            rng = random.Random("floorplan-" + level_id)
            best, best_count, tried = None, None, 0
            for _ in range(600):
                if tried >= 25:
                    break
                made = attempt(rng, PLANS[shape], amount, kinds)
                if made is None:
                    continue
                level = made[0]
                answers = plans.solve(level, limit=200)
                if len(answers) < 2:
                    continue
                wish, answer = pick_wish(rng, level, answers)
                if wish is None:
                    continue
                tried += 1
                if best_count is None or len(answers) < best_count:
                    best, best_count = (level, wish, answer), len(answers)
            level, wish, answer = best
            print(level_id, shape, len(level["rooms"]), "rooms, answers", best_count, "wish", wish, "tried", tried, file=sys.stderr, flush=True)
            out.append('        {"id": "%s", "name": "%s", "reward": "%s",' % (level_id, name, reward))
            out.append('         "plan": %r,' % (level["plan"],))
            out.append('         "windows": %r,' % (sorted(level["windows"]),))
            out.append('         "rooms": %r,' % (level["rooms"],))
            out.append('         "wish": %r,' % (wish,))
            out.append('         "answer": %r},' % ([sorted(list(s) for s in answer[i]) for i in range(len(level["rooms"]))],))
        out.append("    ]},")
    out.append("]")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    (GAME / "levels.py").write_text(main(), encoding="utf-8")
