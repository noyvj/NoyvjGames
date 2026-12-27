"""Write levels.py. A garden has `rows`, `cols`, `features`, `people`, `items`, `clues` and `answer`. Clues are chosen from those the answer keeps
until only that one arrangement is left, then every clue that is not needed is taken away. Run from the game folder: python3 tools/make_levels.py."""

import json
import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
import plots  # noqa: E402

PEOPLE = [("Oren", "who hummed to the bees"), ("Mirel", "who kept spare buttons for everyone"), ("Tobin", "who could whistle like a wren"),
          ("Saffy", "who planted too many beans on purpose"), ("Anwen", "who told the same story better each time"), ("Brannoch", "who mended boats and never charged"),
          ("Hesper", "who never latched the door"), ("Isko", "who counted stars badly and happily"), ("Lume", "who made soup for strangers"),
          ("Farrow", "who sang off key, gladly"), ("Nettie", "who saved every first snowdrop"), ("Corin", "who walked the long way home")]
PLANTS = ["fern", "white bells", "marigold", "thyme mat", "briar rose", "snowdrop", "lantern lily", "sage", "moss cushion", "cornflower"]
# (title, blurb, rows, cols, features, people, stones apart, [(id, name, reward)])
CHAPTERS = [
    ("The pond walk", "Two names at a time, beside the water.", 4, 4, ["pond", "gate"], 2, False,
     [("a1", "The Bee Bench", "the bee corner"), ("a2", "Button Corner", "the button corner"), ("a3", "Wren Song", "the wren corner"),
      ("a4", "Bean Rows", "the bean corner"), ("a5", "The Story Seat", "the story corner")]),
    ("The orchard walk", "Three names, a bench and an old stump.", 4, 5, ["pond", "bench", "gate", "stump"], 3, False,
     [("b1", "Boat Shed Wall", "the boat shed corner"), ("b2", "The Open Door", "the open door corner"), ("b3", "Star Counting", "the star corner"),
      ("b4", "Soup Steps", "the soup step corner"), ("b5", "The Loud Hymnal", "the singing corner")]),
    ("The north wall", "Stones like a little room to themselves.", 5, 5, ["pond", "bench", "gate", "stump"], 3, True,
     [("c1", "First Snowdrop", "the snowdrop corner"), ("c2", "The Long Way", "the long way corner"), ("c3", "Under the Wall", "the wall corner"),
      ("c4", "Rain Barrel", "the rain barrel corner"), ("c5", "Lamp Post", "the lamp post corner")]),
    ("The quiet lawn", "Four names to remember together.", 5, 5, ["pond", "bench", "gate", "stump"], 4, True,
     [("d1", "Midsummer Gathering", "the midsummer corner"), ("d2", "The Ferry Families", "the ferry corner"), ("d3", "Old Neighbours", "the neighbours' corner"),
      ("d4", "The First Settlers", "the settlers' corner"), ("d5", "Room for Everyone", "the open lawn")]),
]


def candidates(rng, garden, answer):
    out = []
    feats = sorted(set(garden["features"].values()))
    n = len(garden["items"])
    for a in range(n):
        for f in feats:
            out += [{"t": "beside", "a": a, "f": f}, {"t": "not_beside", "a": a, "f": f}]
            near = min(plots.apart(garden, answer[a], s) for s in plots.of_feature(garden, f))
            if near in (2, 3):
                out.append({"t": "steps", "a": a, "f": f, "k": near})
        r, c = plots.spot(garden, answer[a])
        out += [{"t": "row", "a": a, "k": r}, {"t": "col", "a": a, "k": c}, {"t": "edge", "a": a}, {"t": "corner", "a": a}]
        for b in range(n):
            if a != b:
                out += [{"t": t, "a": a, "b": b} for t in ("touches", "far", "same_row", "same_col", "north", "west")]
    out = [c for c in out if plots.judge(garden, c, answer) == "kept"]
    rng.shuffle(out)
    # relations between the things first: they make the better puzzle
    weight = {"same_row": 0.15, "same_col": 0.15, "touches": 0.0, "north": 0.25, "west": 0.25, "far": 0.4, "row": 0.3, "col": 0.3, "corner": 0.1, "steps": 0.15, "beside": 0.0, "not_beside": 0.35, "edge": 0.3}
    out.sort(key=lambda c: rng.random() * 0.6 + weight[c["t"]])
    return out


def make(rng, rows, cols, feats, count, separate):
    for _ in range(600):
        squares = rng.sample(range(rows * cols), len(feats) + count * 2)
        features = {str(s): f for s, f in zip(squares, feats)}
        answer = squares[len(feats):]
        folk = rng.sample(PEOPLE, count)
        plants = rng.sample(PLANTS, count)
        items, people = [], []
        for (name, memory), plant in zip(folk, plants):
            people.append({"name": name, "memory": memory})
            items.append({"name": "%s's stone" % name, "kind": "stone"})
            items.append({"name": "%s's %s" % (name, plant), "kind": "plant"})
        garden = {"rows": rows, "cols": cols, "features": features, "people": people, "items": items, "clues": []}
        if separate:
            if plots.judge(garden, {"t": "no_touch"}, answer) != "kept":
                continue
            garden["clues"].append({"t": "no_touch"})
        pool = candidates(rng, garden, answer)
        pinned = 0
        while True:
            other = [s for s in plots.solutions(garden) if s != answer]
            if not other:
                break
            # the next clue must rule out an arrangement that is still possible
            for clue in pool:
                pin = clue["t"] in ("row", "col", "corner", "steps")
                if not (pin and pinned >= count) and plots.judge(garden, clue, other[0]) == "broken":
                    pinned += pin
                    garden["clues"].append(clue)
                    pool.remove(clue)
                    break
            else:
                break
        if plots.solutions(garden) != [answer]:
            continue
        for clue in list(garden["clues"][::-1]):
            rest = [c for c in garden["clues"] if c is not clue]
            if len(plots.solutions(dict(garden, clues=rest))) == 1:
                garden["clues"] = rest
        if separate and not any(c["t"] == "no_touch" for c in garden["clues"]):
            continue
        if not count + 1 <= len(garden["clues"]) <= count * 3 + 2:
            continue
        rng.shuffle(garden["clues"])
        garden["answer"] = answer
        return garden
    raise SystemExit("no garden found")


def main():
    rng = random.Random(8533)
    chapters = []
    for title, blurb, rows, cols, feats, count, separate, metas in CHAPTERS:
        out = []
        for lid, name, reward in metas:
            garden = make(rng, rows, cols, feats, count, separate)
            out.append(dict(garden, id=lid, name=name, reward=reward, note=""))
            print(lid, flush=True)
        chapters.append({"title": title, "blurb": blurb, "levels": out})
    body = '"""Written by tools/make_levels.py; do not edit by hand."""\n\nimport json\n\nCHAPTERS = json.loads(r"""\n%s\n""")\n'
    rows = ",\n".join('{"title": %s, "blurb": %s, "levels": [\n%s]}' % (json.dumps(c["title"]), json.dumps(c["blurb"]),
                      ",\n".join(json.dumps(lv, separators=(",", ":")) for lv in c["levels"])) for c in chapters)
    (GAME / "levels.py").write_text(body % ("[" + rows + "]"), encoding="utf-8")


if __name__ == "__main__":
    main()
