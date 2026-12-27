"""Write levels.py. A brew has `case` (who is troubled), `slots` ({"key", "items"}), `clues` ({"keeper", "c"}, see brew.py) and `answer` (a number per
slot). Clues are added until one brew is left, then every clue that is not needed is taken out, so each one matters. Later chapters carry a clue that
builds on an earlier brew. Run from the game folder: python3 tools/make_levels.py."""

import json
import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
import brew  # noqa: E402

KEEPERS = ["Bram", "Sorrel", "Odile", "Teasel", "Fitch", "Wenna"]
# (title, blurb, {slot: choices}, clue kinds, [(id, complaint name, reward, case)])
BASIC = ("has", "no", "one_of", "never", "needs", "slot", "not_fact", "count")
CHAPTERS = [
    ("Small troubles", "A base and a leaf.", {"base": 3, "leaf": 4}, ("no", "one_of", "never", "needs", "slot", "not_fact"), [
        ("a1", "The long yawns", "Yawn Brew", "Bram cannot stop yawning since the roof went on."),
        ("a2", "Lantern squint", "Squint Brew", "Teasel reads so late that every lamp looks like two."),
        ("a3", "Echo ears", "Echo Brew", "Odile came up from the mine and still hears everything twice."),
        ("a4", "Sawdust sneezes", "Sneeze Brew", "Sorrel sneezes in threes, and only on windy days."),
        ("a5", "Puddle socks", "Sock Brew", "Fitch's feet will not stay warm after crossing the ford.")]),
    ("Kettle cures", "A base, a leaf and a root.", {"base": 3, "leaf": 4, "root": 3}, BASIC + ("same", "differ"), [
        ("b1", "Moth thoughts", "Moth Brew", "Wenna's thoughts keep circling the lamp and will not land."),
        ("b2", "Sideways hiccups", "Hiccup Brew", "Bram hiccups, and each one tips him a little to the left."),
        ("b3", "The grumbles", "Grumble Brew", "Sorrel has been cross with a plank since breakfast."),
        ("b4", "Misplaced elbows", "Elbow Brew", "Fitch keeps knocking over jars that are not in the way."),
        ("b5", "Cellar gloom", "Gloom Brew", "Odile says the dark has followed them upstairs.")]),
    ("Slow simmer", "Now the method matters too.", {"base": 3, "leaf": 4, "root": 3, "finish": 3}, BASIC + ("same", "differ"), [
        ("c1", "Ink fingers", "Ink Brew", "Teasel's fingers have been blue for a week and they are tired of it."),
        ("c2", "Whistling nose", "Whistle Brew", "Bram's nose whistles whenever he measures something."),
        ("c3", "Fog in the head", "Clearing Brew", "Sorrel walked into the same tree twice."),
        ("c4", "Restless knees", "Stillness Brew", "Fitch cannot sit still long enough to finish a gear."),
        ("c5", "Lamp dreams", "Dream Brew", "Wenna dreams of lamps that need filling and wakes to fill them.")]),
    ("The full shelf", "More jars to choose from.", {"base": 4, "leaf": 5, "root": 4, "finish": 3}, BASIC + ("same", "differ"), [
        ("d1", "Winter nose", "Nose Brew", "Odile's nose is as cold as the pit rail."),
        ("d2", "The borrowed cough", "Cough Brew", "Teasel coughs only when somebody else is about to."),
        ("d3", "Heavy eyelids", "Eyelid Brew", "Bram fell asleep holding a hammer, standing up."),
        ("d4", "Jumpy shadow", "Shadow Brew", "Fitch's shadow flinches half a moment early."),
        ("d5", "Sore listening", "Listening Brew", "Wenna has listened to everyone's troubles all day and has one of their own.")]),
    ("Pages that lean on pages", "Some brews are made from older ones.", {"base": 4, "leaf": 5, "root": 4, "finish": 3}, BASIC + ("same", "differ"), [
        ("e1", "Second yawns", "Deeper Yawn Brew", "The long yawns are back, and bigger."),
        ("e2", "Echo, again", "Second Echo Brew", "Now Teasel hears everything twice as well."),
        ("e3", "Harvest sneezes", "Harvest Brew", "The sneezes return with the last sheaves."),
        ("e4", "Deep grumbles", "Plank Brew", "The plank has been forgiven, and unforgiven."),
        ("e5", "Double squint", "Lamp Brew", "Two lamps now look like four.")]),
    ("The last chapter", "Every jar on the shelf, and a last pinch.", {"base": 4, "leaf": 5, "root": 4, "finish": 4, "pinch": 4},
     BASIC + ("same", "differ"), [
        ("f1", "The builder's doubt", "Bram's Page", "Bram lies awake wondering if the second floor will hold."),
        ("f2", "The counted trees", "Sorrel's Page", "Sorrel cannot stop counting, even with eyes shut."),
        ("f3", "The quiet descent", "Odile's Page", "Odile wants company down the shaft but will not ask."),
        ("f4", "The torn record", "Teasel's Page", "Teasel cannot settle after mending a page they once hid."),
        ("f5", "Looking after Wenna", "Wenna's Page", "Everyone agrees it is Wenna's turn to be looked after.")]),
]
BUILDS = {"e1": ("like", "a1"), "e2": ("share", "a3"), "e3": ("like", "a4"), "e4": ("share", "b3"), "e5": ("like", "a2"),
          "f1": ("share", "c2"), "f2": ("share", "c3"), "f3": ("like", "b5"), "f4": ("share", "c1"), "f5": ("share", "d5")}
WEIGHT = {"has": 0.15, "no": 0.6, "one_of": 1.2, "never": 1.0, "needs": 1.0, "slot": 0.8, "not_fact": 0.6, "count": 1.2, "same": 1.0, "differ": 1.0}
# item lists by slot: the fixed order of the jars
SHELF = {key: [n for n, x in brew.THINGS_IN_JARS.items() if x[0] == key] for key in brew.SLOT_NAMES}


def pool(level, kinds, made):
    keys = brew.keys(level)
    items = [n for s in level["slots"] for n in s["items"]]
    facts = sorted({f for n in items for f in brew.facts(n)})
    out = []
    if "has" in kinds:
        out += [["has", n] for n in items]
    if "no" in kinds:
        out += [["no", n] for n in items]
    for i, a in enumerate(items):
        for b in items[i + 1:]:
            if brew.THINGS_IN_JARS[a][0] == brew.THINGS_IN_JARS[b][0]:
                continue
            out += [[k, a, b] for k in ("one_of", "never") if k in kinds]
            if "needs" in kinds:
                out += [["needs", a, b], ["needs", b, a]]
    if "slot" in kinds:
        out += [["slot", k, f] for k in keys for f in facts]
    if "not_fact" in kinds:
        out += [["not_fact", f] for f in facts]
    if "count" in kinds:
        out += [["count", f, n] for f in facts for n in (1, 2, 3)]
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            out += [[k, a, b] for k in ("same", "differ") if k in kinds]
    return [c for c in out if brew.holds(c, made, {})]


def make(rng, shape, kinds, build, earlier, size):
    for _ in range(600):
        level = {"slots": [{"key": k, "items": sorted(rng.sample(SHELF[k], n), key=SHELF[k].index)} for k, n in shape.items()]}
        picks = [rng.randrange(len(s["items"])) for s in level["slots"]]
        made = brew.recipe(level, picks)
        first = []
        if build:
            kind, other = build
            old = earlier[other]
            if any(k not in made or old[k] not in level["slots"][brew.keys(level).index(k)]["items"] for k in old):
                continue
            if kind == "like":
                differ = rng.choice(list(old))
                for k in old:
                    if k != differ:
                        picks[brew.keys(level).index(k)] = level["slots"][brew.keys(level).index(k)]["items"].index(old[k])
                made = brew.recipe(level, picks)
                if made[differ] == old[differ]:
                    continue
                first = [["like", other, differ]]
            else:
                same = sum(made[k] == old[k] for k in old)
                if not 1 <= same < len(old):
                    continue
                first = [["share", other, same]]
        left = [b for _, b in brew.every_brew(level) if all(brew.holds(c, b, earlier) for c in first)]
        clues = pool(level, kinds, made)
        clues.sort(key=lambda c: rng.random() / WEIGHT[c[0]])
        chosen, used = list(first), {}
        for clue in clues:
            if len(left) == 1:
                break
            if used.get(clue[0], 0) >= 2:
                continue
            kept = [b for b in left if brew.holds(clue, b, earlier)]
            if len(kept) < len(left) * 0.8:
                chosen.append(clue)
                used[clue[0]] = used.get(clue[0], 0) + 1
                left = kept
        for clue in clues:                       # finish off with whatever still cuts
            if len(left) == 1:
                break
            kept = [b for b in left if brew.holds(clue, b, earlier)]
            if len(kept) < len(left):
                chosen.append(clue)
                left = kept
        if len(left) != 1:
            continue
        for clue in sorted(chosen, key=lambda c: (WEIGHT.get(c[0], 9), rng.random())):
            rest = [c for c in chosen if c is not clue]
            if len(brew.solutions(level, earlier, rest)) == 1:
                chosen = rest
        if build and not any(c[0] == build[0] for c in chosen):
            continue
        if not size[0] <= len(chosen) <= size[1] or sum(c[0] == "has" for c in chosen) > 1:
            continue
        rng.shuffle(chosen)
        level["answer"] = picks
        voices = rng.sample(KEEPERS, len(KEEPERS))
        level["clues"] = [{"keeper": voices[i % len(voices)], "c": c} for i, c in enumerate(chosen)]
        return level
    raise SystemExit("no brew found %r %r" % (shape, build))


SIZES = [(2, 4), (3, 5), (4, 7), (4, 7), (3, 7), (5, 9)]


def main():
    rng, earlier = random.Random(8123), {}
    lines = ['"""Remedy Book\'s brews. Generated by tools/make_levels.py: do not edit by hand. The fields are explained there."""', "", "CHAPTERS = ["]
    for ci, (title, blurb, shape, kinds, cases) in enumerate(CHAPTERS):
        lines.append('    {"title": %s, "blurb": %s, "levels": [' % (json.dumps(title), json.dumps(blurb)))
        for lid, name, reward, case in cases:
            level = make(rng, shape, kinds, BUILDS.get(lid), earlier, SIZES[ci])
            earlier[lid] = brew.recipe(level, level["answer"])
            print(lid, len(level["clues"]), flush=True)
            lines.append('        {"id": %s, "name": %s, "reward": %s,' % (json.dumps(lid), json.dumps(name), json.dumps(reward)))
            lines.append('         "case": %s,' % json.dumps(case))
            lines.append('         "slots": [')
            lines += ["             %s," % json.dumps(s) for s in level["slots"]]
            lines.append("         ],")
            lines.append('         "clues": [')
            lines += ["             %s," % json.dumps(c) for c in level["clues"]]
            lines.append("         ],")
            lines.append('         "answer": %s},' % json.dumps(level["answer"]))
        lines.append("    ]},")
    lines.append("]")
    (GAME / "levels.py").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
