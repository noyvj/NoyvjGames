"""Write levels.py: seeded skies and plates, kept only when each night has one best slide (by two dots or more), the only straight steady paths are
the real wanderers, and the only changing star is the flickering one. Run from the game folder: python3 tools/make_levels.py."""

import json
import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
import plates  # noqa: E402

# (title, blurb, nights, stars, wanderers, flashes, flicker, [(id, name, note)])
CHAPTERS = [
    ("Clear nights", "Three plates, one wanderer.", 3, 7, 1, 0, False,
     [("a1", "Plate Box One", "The first box from the shelf."), ("a2", "Low East", "Near the rising stars."), ("a3", "The Thin Cluster", "Only a few dots."),
      ("a4", "Over the Chimney", "Taken from the cabin window."), ("a5", "Still Air", "A sharp, cold night."), ("a6", "Margin Notes", "The observer wrote 'look'.")]),
    ("Scratched plates", "Flaws and flashes show on one night only.", 3, 8, 1, 3, False,
     [("b1", "Thumbprint", "Someone held this one wrong."), ("b2", "Damp Corner", "Spots from the cellar."), ("b3", "Meteor Night", "Things streaked past."),
      ("b4", "Cracked Glass", "Glued back together."), ("b5", "Dust Plate", "It needs a soft cloth."), ("b6", "Sparks", "The stove was lit too near.")]),
    ("Two travellers", "Two wanderers on each survey.", 3, 8, 2, 2, False,
     [("c1", "The Pair", "They keep their distance."), ("c2", "Crossing", "Their paths come close."), ("c3", "Slow and Quick", "One hurries."),
      ("c4", "Winter Guests", "Seen only this season."), ("c5", "Two Lanterns", "The observer's nickname."), ("c6", "Ferry Lights", "Back and forth across.")]),
    ("A flickering star", "Four nights, and one star that will not hold its light.", 4, 8, 1, 3, True,
     [("d1", "The Wink", "It was noted twice."), ("d2", "Candle Star", "Bright, then faint."), ("d3", "Heartbeat", "Regular as anything."),
      ("d4", "Old Flame", "The same one, years later."), ("d5", "Shy One", "Mostly faint."), ("d6", "The Signal Star", "Someone thought it spoke.")]),
    ("The full survey", "Two wanderers, a flickering star and flaws.", 4, 8, 2, 3, True,
     [("e1", "Box Nine", "Never opened until now."), ("e2", "The Deep Patch", "Crowded with dots."), ("e3", "Last Autumn", "The observer was tired."),
      ("e4", "The Unfinished Page", "Half the labels are missing."), ("e5", "Eve of Leaving", "Packed in a hurry."), ("e6", "Final Plate", "The catalogue ends here.")]),
]


def sky(rng, nights, stars, wanderers, flashes, flicker):
    offs = [(0, 0)] + [(rng.choice(plates.SHIFTS), rng.choice(plates.SHIFTS)) for _ in range(nights - 1)]
    taken = [set() for _ in range(nights)]                       # sky places used, per night
    seen = lambda spot, n: plates.inside(spot[0] - offs[n][0], spot[1] - offs[n][1])
    dots = [[] for _ in range(nights)]

    def put(night, spot, size):
        taken[night].add(spot)
        if seen(spot, night):
            dots[night].append([spot[0] - offs[night][0], spot[1] - offs[night][1], size])

    movers = []
    while len(movers) < wanderers:
        x, y = rng.randrange(7), rng.randrange(7)
        vx, vy = rng.choice([-2, -1, 0, 1, 2]), rng.choice([-2, -1, 0, 1, 2])
        path = [(x + n * vx, y + n * vy) for n in range(nights)]
        if (vx, vy) == (0, 0) or not all(seen(p, n) and plates.inside(*p) and p not in taken[n] for n, p in enumerate(path)):
            continue
        size = rng.choice([1, 2, 3])
        for n, p in enumerate(path):
            put(n, p, size)
        movers.append(path)
    flick = None
    spots = [(x, y) for x in range(7) for y in range(7)]
    rng.shuffle(spots)
    wanted = stars + (1 if flicker else 0)
    for spot in spots:
        if not wanted:
            break
        if any(spot in t for t in taken) or sum(seen(spot, n) for n in range(nights)) < nights:
            continue
        if flicker and flick is None:
            sizes = [rng.choice([1, 3]) for _ in range(nights)]
            if len(set(sizes)) < 2:
                continue
            for n in range(nights):
                put(n, spot, sizes[n])
            flick = {"at": list(spot), "sizes": sizes}
        else:
            size = rng.choice([1, 2, 3])
            for n in range(nights):
                put(n, spot, size)
        wanted -= 1
    added = 0
    for _ in range(100):
        if added == flashes:
            break
        night = rng.randrange(nights)
        spot = (rng.randrange(-1, 8), rng.randrange(-1, 8))
        if seen(spot, night) and not any(spot in t for t in taken):
            put(night, spot, rng.choice([1, 2, 3]))
            added += 1
    if wanted or added < flashes:
        return None
    return {"offs": [list(o) for o in offs], "plates": [sorted(d, key=lambda p: (p[1], p[0])) for d in dots], "movers": [[list(p) for p in m] for m in movers],
            "flicker": flick}


def good(level):
    offs = [tuple(o) for o in level["offs"]]
    p = level["plates"]
    for night in range(1, len(p)):
        scores = sorted((plates.lined_up(p, night, (dx, dy)) for dx in plates.SHIFTS for dy in plates.SHIFTS), reverse=True)
        if plates.best_offs(p, night) != [offs[night]] or scores[0] - scores[1] < 3:
            return False
    found = plates.tracks(p, offs)
    real = sorted([tuple(tuple(s) for s in m) for m in level["movers"]])
    if sorted(tuple(t) for t in found) != real:
        return False
    flick = plates.flickering(p, offs)
    return flick == ([tuple(level["flicker"]["at"])] if level["flicker"] else [])


def main():
    lines = ['"""Generated by tools/make_levels.py. Edit the generator, not this file."""', "", "CHAPTERS = ["]
    for ci, (title, blurb, nights, stars, wanderers, flashes, flicker, names) in enumerate(CHAPTERS):
        lines.append('    {"title": %s, "blurb": %s, "levels": [' % (json.dumps(title), json.dumps(blurb)))
        for li, (lid, name, note) in enumerate(names):
            rng = random.Random(6600 + ci * 100 + li)
            while True:
                level = sky(rng, nights, stars, wanderers, flashes, flicker)
                if level and any(tuple(o) != (0, 0) for o in level["offs"]) and good(level):
                    break
            # movers are written as [column, row] on each night's own plate
            level["movers"] = [[[p[0] - level["offs"][n][0], p[1] - level["offs"][n][1]] for n, p in enumerate(m)] for m in level["movers"]]
            level = dict({"id": lid, "name": name, "note": note, "reward": name + " entry"}, **level)
            lines.append("        " + repr(level) + ",")
            print(lid, file=sys.stderr, flush=True)
        lines.append("    ]},")
    lines.append("]")
    (GAME / "levels.py").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
