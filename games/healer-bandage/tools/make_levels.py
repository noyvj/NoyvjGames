"""Write levels.py. A limb has `rows`, `cols`, `cells`, `start`, `end`, `straight`, `turn`, `knots`, `answer` (a whole wrap with the fewest turns)
and `par` (that number of turns). A shape is kept only when the whole search finds few wraps. Run from the game folder: python3 tools/make_levels.py."""

import json
import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
import wrap  # noqa: E402

# (title, blurb, rows, cols, squares removed, fixed tuck, splints+joints, knots, (fewest, most) wraps, [(id, name, reward)])
CHAPTERS = [
    ("Scrapes", "Plain shapes: cover every square once.", 4, 4, (2, 3), False, 0, 0, (2, 8),
     [("a1", "A Moth's Wing", "a moth with a mended wing"), ("a2", "The Miller's Wrist", "the miller, waving"),
      ("a3", "A Cracked Cup", "a cup that holds tea again"), ("a4", "A Fox Cub's Paw", "a fox cub on four paws"),
      ("a5", "The Walking Stick", "a walking stick, bound tight")]),
    ("The tuck", "The end of the bandage has to tuck in at one square.", 5, 4, (2, 4), True, 0, 0, (1, 5),
     [("b1", "A Heron's Knee", "a heron standing tall"), ("b2", "The Old Kite", "a kite ready to fly"), ("b3", "A Toad's Back", "a toad, very pleased"),
      ("b4", "The Kettle Handle", "a kettle that can be lifted"), ("b5", "A Lamb's Ear", "a lamb with both ears up")]),
    ("Splints and joints", "Splints stay straight and joints must bend.", 5, 5, (3, 5), True, 3, 0, (1, 4),
     [("c1", "The Ferry Oar", "an oar back in the water"), ("c2", "An Owl's Wing", "an owl gliding again"), ("c3", "A Rag Doll", "a rag doll, whole"),
      ("c4", "The Bough", "a bough that still buds"), ("c5", "A Carter's Ankle", "the carter, dancing a little")]),
    ("Knots", "Tie the knots on the way, in order.", 6, 5, (4, 6), False, 3, 3, (1, 3),
     [("d1", "A Deer's Antler", "a deer with a crown again"), ("d2", "The Bellows", "bellows that breathe"),
      ("d3", "A Badger's Shoulder", "a badger back at digging"), ("d4", "The Weathervane", "a weathervane that turns"),
      ("d5", "The Caretaker's Neck", "a caretaker that can nod")]),
]


def connected(limb):
    near = wrap.neighbours(limb)
    seen, todo = {limb["cells"][0]}, [limb["cells"][0]]
    while todo:
        for t in near[todo.pop()]:
            if t not in seen:
                seen.add(t)
                todo.append(t)
    return len(seen) == len(limb["cells"])


def make(rng, rows, cols, removed, tuck, extras, knots, span):
    for _ in range(20000):
        gone = set(rng.sample(range(rows * cols), rng.randint(*removed)))
        limb = {"rows": rows, "cols": cols, "cells": [s for s in range(rows * cols) if s not in gone], "end": None,
                "straight": [], "turn": [], "knots": []}
        if not connected(limb):
            continue
        limb["start"] = rng.choice(limb["cells"])
        plain = wrap.solutions(limb, 400)
        if not plain or len(plain) >= 400:
            continue
        goal = rng.choice(plain)
        if tuck:
            limb["end"] = goal[-1]
        inner = list(range(1, len(goal) - 1))
        rng.shuffle(inner)
        for i in inner[:extras]:
            kind = "straight" if goal[i] - goal[i - 1] == goal[i + 1] - goal[i] else "turn"
            limb[kind].append(goal[i])
        if knots:
            picks = sorted(rng.sample(inner[extras:], knots))
            limb["knots"] = [goal[i] for i in picks]
        found = wrap.solutions(limb, span[1] + 1)
        if not span[0] <= len(found) <= span[1]:
            continue
        best = min(found, key=lambda p: (wrap.turns(p), p))
        if extras and (not limb["straight"] or not limb["turn"]):
            continue
        limb["answer"], limb["par"] = best, wrap.turns(best)
        return limb
    raise SystemExit("no shape found")


def main():
    rng = random.Random(6318)
    chapters = []
    for title, blurb, rows, cols, removed, tuck, extras, knots, span, metas in CHAPTERS:
        out = []
        for lid, name, reward in metas:
            limb = make(rng, rows, cols, removed, tuck, extras + (1 if extras and lid[1] > "3" else 0), knots, span)
            out.append(dict(limb, id=lid, name=name, reward=reward, note=""))
            print(lid, flush=True)
        chapters.append({"title": title, "blurb": blurb, "levels": out})
    body = '"""Written by tools/make_levels.py; do not edit by hand."""\n\nimport json\n\nCHAPTERS = json.loads(r"""\n%s\n""")\n'
    rows = ",\n".join('{"title": %s, "blurb": %s, "levels": [\n%s]}' % (json.dumps(c["title"]), json.dumps(c["blurb"]),
                      ",\n".join(json.dumps(lv, separators=(",", ":")) for lv in c["levels"])) for c in chapters)
    (GAME / "levels.py").write_text(body % ("[" + rows + "]"), encoding="utf-8")


if __name__ == "__main__":
    main()
