"""Write levels.py: seeded coasts and roads, cut into squares, with just enough pencil marks left that the squares fit one way only.
Run from the game folder: python3 tools/make_levels.py."""

import json
import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
import chart  # noqa: E402

LANDMARKS = ["cabin", "well", "mill", "standing stone", "bell tower", "orchard", "lookout"]
# (chapter title, blurb, rows, cols, share of the frame marks kept, roads drawn, [(id, name, reward)])
CHAPTERS = [
    ("Pocket sheets", "Nine fragments and a full frame of pencil marks.", 3, 3, 1.0, 3,
     [("a1", "The Home Clearing", "Clearing sheet"), ("a2", "Mill Pond", "Pond sheet"), ("a3", "North Ford", "Ford sheet"),
      ("a4", "The Long Shore", "Shore sheet"), ("a5", "Orchard Lane", "Orchard sheet")]),
    ("Valley sheets", "Twelve fragments, and some marks rubbed out.", 4, 3, 0.7, 4,
     [("b1", "Heron Water", "Heron sheet"), ("b2", "The Old Road", "Road sheet"), ("b3", "Sallow Bank", "Bank sheet"),
      ("b4", "Stone Bridge", "Bridge sheet"), ("b5", "West Hollow", "Hollow sheet")]),
    ("Coast sheets", "Sixteen fragments and half a frame.", 4, 4, 0.5, 5,
     [("c1", "Grey Sound", "Sound sheet"), ("c2", "Lantern Point", "Point sheet"), ("c3", "The Two Bays", "Bay sheet"),
      ("c4", "Curlew Flats", "Flats sheet"), ("c5", "Far Landing", "Landing sheet")]),
    ("The great survey", "Twenty fragments and only a few marks.", 5, 4, 0.3, 6,
     [("d1", "The Forest North", "North survey"), ("d2", "The Forest East", "East survey"), ("d3", "The Forest South", "South survey"),
      ("d4", "The Forest West", "West survey"), ("d5", "The Whole Country", "Great survey")]),
]


def coast(rng, rows, cols):
    """Ground at every corner point: water grows out from a few pools."""
    water = set()
    for _ in range(rng.randint(2, 3)):
        r, c = rng.randint(0, rows), rng.choice((0, cols, rng.randint(0, cols)))
        for _ in range(rng.randint(3, rows + cols)):
            water.add((r, c))
            dr, dc = rng.choice(((0, 1), (1, 0), (0, -1), (-1, 0)))
            r, c = min(rows, max(0, r + dr)), min(cols, max(0, c + dc))
    return water


def cut(rng, rows, cols, water, roads):
    tiles = []
    for r in range(rows):
        for c in range(cols):
            corners = [int(p in water) for p in ((r, c), (r, c + 1), (r + 1, c + 1), (r + 1, c))]
            tiles.append({"corners": corners, "roads": [0, 0, 0, 0], "mark": ""})

    def open_sides(spot):
        level = {"rows": rows, "cols": cols}
        return [(side, other) for side, other in chart.neighbours(level, spot)
                if chart.edge(tiles[spot], side)[:2] == (0, 0)]

    def lay(spot, side, other):
        point = tiles[spot]["roads"][side] or rng.randint(1, 3)
        tiles[spot]["roads"][side] = point
        if other is not None:
            tiles[other]["roads"][chart.FACING[side]] = point

    for _ in range(roads):
        spot, last = rng.randrange(rows * cols), None
        for _ in range(rng.randint(2, rows + cols)):
            ways = [(s, o) for s, o in open_sides(spot) if o != last]
            if not ways:
                break
            side, other = rng.choice(ways)
            lay(spot, side, other)
            if other is None:
                break
            last, spot = spot, other
    land = [i for i, t in enumerate(tiles) if sum(t["corners"]) == 0]
    for name, i in zip(rng.sample(LANDMARKS, min(len(land), 2)), rng.sample(land, min(len(land), 2))):
        tiles[i]["mark"] = name
    return tiles


def make(rng, rows, cols, keep, roads):
    for _ in range(20000):
        water = coast(rng, rows, cols)
        if not 0.15 < len(water) / ((rows + 1) * (cols + 1)) < 0.55:
            continue
        tiles = cut(rng, rows, cols, water, roads)
        if len({(tuple(t["corners"]), tuple(t["roads"])) for t in tiles}) != len(tiles):
            continue
        order = list(range(rows * cols))
        rng.shuffle(order)                                  # order[i] is the space the i-th listed fragment belongs in
        level = {"rows": rows, "cols": cols, "tiles": [tiles[s] for s in order], "home": order}
        full = []
        for spot in range(rows * cols):
            for side, other in chart.neighbours(level, spot):
                if other is None:
                    full.append([spot, side, *chart.edge(tiles[spot], side)])
        level["frame"] = full
        if chart.solutions(level) != [chart.answer(level)]:
            continue
        target = round(len(full) * keep)
        for mark in rng.sample(full, len(full)):
            if len(level["frame"]) <= target:
                break
            trimmed = [m for m in level["frame"] if m is not mark]
            if len(chart.solutions(dict(level, frame=trimmed))) == 1:
                level["frame"] = trimmed
        if len(level["frame"]) > target + 2:
            continue
        return level
    raise SystemExit("no map found")


def main():
    rng, out = random.Random(2207), []
    for title, blurb, rows, cols, keep, roads, sheets in CHAPTERS:
        levels = []
        for lid, name, reward in sheets:
            level = {"id": lid, "name": name, "reward": reward}
            level.update(make(rng, rows, cols, keep, roads))
            levels.append(level)
            print(lid, "marks", len(level["frame"]), "of", 2 * (rows + cols), flush=True)
        out.append({"title": title, "blurb": blurb, "levels": levels})
    lines = ['"""Map Restoration\'s sheets. Generated by tools/make_levels.py: do not edit by hand. The fields are explained in chart.py."""', "", "CHAPTERS = ["]
    for chapter in out:
        lines.append('    {"title": %s, "blurb": %s, "levels": [' % (json.dumps(chapter["title"]), json.dumps(chapter["blurb"])))
        for lv in chapter["levels"]:
            lines.append('        {"id": %s, "name": %s, "reward": %s, "rows": %d, "cols": %d,' % (
                json.dumps(lv["id"]), json.dumps(lv["name"]), json.dumps(lv["reward"]), lv["rows"], lv["cols"]))
            lines.append('         "home": %s,' % json.dumps(lv["home"]))
            lines.append('         "frame": %s,' % json.dumps(lv["frame"]))
            lines.append('         "tiles": [')
            lines += ["             %s," % json.dumps(t) for t in lv["tiles"]]
            lines.append("         ]},")
        lines.append("    ]},")
    lines.append("]")
    (GAME / "levels.py").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
