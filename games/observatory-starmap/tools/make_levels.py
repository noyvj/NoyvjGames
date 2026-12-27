"""Write levels.py: seeded random skies, kept only when exactly one line keeps every rule and each special rule is needed.
Run from the game folder: python3 tools/make_levels.py."""

import json
import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
import figure  # noqa: E402

# (title, blurb, settings, [(id, name, note)])
CHAPTERS = [
    ("First evenings", "Two shapes of star, taking turns along the line.",
     {"w": 6, "h": 6, "count": 6, "reach": 3, "pattern": [0, 1], "extra": 5},
     [("a1", "The Kettle", "A small figure low over the pines."), ("a2", "The Oar", "The keeper drew it on a winter night."),
      ("a3", "The Gate", "It rises after the lamp is lit."), ("a4", "The Spoon", "Short and crooked."), ("a5", "The Bellows", "Named for a smith.")]),
    ("Three lights", "Round, diamond and three-point stars take turns.",
     {"w": 7, "h": 7, "count": 7, "reach": 3, "pattern": [0, 1, 2], "extra": 8},
     [("b1", "The Heron", "Long legs, still water."), ("b2", "The Ladder", "A figure for the tower climber."), ("b3", "The Fox Cub", "It hides among faint stars."),
      ("b4", "The Well Rope", "Seen best in cold air."), ("b5", "The Anvil", "Heavy and square-shouldered.")]),
    ("Long strides", "Each line is at least as long as the one before, and the ending star is marked.",
     {"w": 7, "h": 7, "count": 7, "reach": 4, "pattern": [0, 1], "extra": 8, "rising": True, "end": True},
     [("c1", "The Comet Rake", "It opens wider as it goes."), ("c2", "The Stag", "Its antlers come last."), ("c3", "The River Bend", "Slow, then wide."),
      ("c4", "The Sail", "The keeper called it a lost boat."), ("c5", "The Watchman", "He steps longer as the night goes.")]),
    ("Closed figures", "Three shapes take turns, and the last star joins back to the lamp star.",
     {"w": 7, "h": 7, "count": 7, "reach": 3, "pattern": [0, 1, 2], "extra": 7, "closed": True},
     [("d1", "The Crown of Reeds", "A ring that is not round."), ("d2", "The Lantern", "Closed against the wind."), ("d3", "The Cabin", "The almanac's own house."),
      ("d4", "The Great Bell", "It was the keeper's favourite."), ("d5", "The Observer", "The last page of the almanac.")]),
]


def sky(rng, cfg):
    """A sky with a hidden figure in it, or None."""
    w, h, count = cfg["w"], cfg["h"], cfg["count"]
    cells = [(r, c) for r in range(h) for c in range(w)]
    rng.shuffle(cells)
    stars = [[r, c, cfg["pattern"][0]] for r, c in cells[:1]]
    line, free = [0], cells[1:]
    for k in range(1, count):
        options = []
        for cell in free:
            trial = stars + [[cell[0], cell[1], cfg["pattern"][k % len(cfg["pattern"])]]]
            level = dict(cfg, stars=trial, count=count, end=None)
            if not figure.refusal(level, line, len(trial) - 1):
                options.append(cell)
        if not options:
            return None
        cell = rng.choice(options)
        free.remove(cell)
        stars.append([cell[0], cell[1], cfg["pattern"][k % len(cfg["pattern"])]])
        line.append(len(stars) - 1)
    # the other stars must not sit on the hidden lines
    added = 0
    for cell in free:
        if added == cfg["extra"]:
            break
        if any(figure._on(stars[line[i]], stars[line[i + 1]], cell) for i in range(count - 1)):
            continue
        if cfg.get("closed") and figure._on(stars[line[-1]], stars[line[0]], cell):
            continue
        stars.append([cell[0], cell[1], rng.choice(cfg["pattern"])])
        added += 1
    if added < cfg["extra"]:
        return None
    order = list(range(len(stars)))
    rng.shuffle(order)
    new = [None] * len(stars)
    where = {}
    for old, star in enumerate(stars):
        where[old] = order.index(old)
        new[where[old]] = star
    answer = [where[i] for i in line]
    level = {"w": w, "h": h, "stars": new, "start": answer[0], "count": count, "reach": cfg["reach"], "pattern": cfg["pattern"],
             "ringed": [], "end": answer[-1] if cfg.get("end") else None, "answer": answer}
    for key in ("rising", "closed"):
        if cfg.get(key):
            level[key] = True
    return level if figure.complete(level, answer) else None


def make(rng, cfg):
    while True:
        level = sky(rng, cfg)
        if level is None:
            continue
        for _ in range(4):
            found = figure.solutions(level, limit=40)
            others = [f for f in found if f != level["answer"]]
            if not others:
                break
            # ring a star of the answer that the other figures miss
            score = {s: sum(1 for f in others if s not in f) for s in level["answer"][1:] if s not in level["ringed"]}
            best = max(score, key=lambda s: score[s])
            if not score[best]:
                break
            level["ringed"].append(best)
        if figure.solutions(level, limit=2) != [level["answer"]] or len(level["ringed"]) > 3:
            continue
        for star in list(level["ringed"]):           # no ring to spare
            rest = [s for s in level["ringed"] if s != star]
            if figure.solutions(dict(level, ringed=rest), limit=2) == [level["answer"]]:
                level["ringed"] = rest
        if level.get("rising") and figure.solutions(dict(level, rising=False), limit=2) == [level["answer"]]:
            continue
        if level.get("closed") and figure.solutions(dict(level, closed=False), limit=2) == [level["answer"]]:
            continue
        return level


def main():
    out = []
    for ci, (title, blurb, cfg, names) in enumerate(CHAPTERS):
        levels = []
        for li, (lid, name, note) in enumerate(names):
            rng = random.Random(9100 + ci * 100 + li)
            level = make(rng, cfg)
            level.update({"id": lid, "name": name, "note": note, "reward": name + " page"})
            levels.append(level)
            print(lid, len(level["ringed"]), level["ringed"], file=sys.stderr)
        out.append({"title": title, "blurb": blurb, "levels": levels})
    lines = ['"""Generated by tools/make_levels.py. Edit the generator, not this file."""', "", "CHAPTERS = ["]
    for chapter in out:
        lines.append('    {"title": %s, "blurb": %s, "levels": [' % (json.dumps(chapter["title"]), json.dumps(chapter["blurb"])))
        for level in chapter["levels"]:
            lines.append("        " + repr(level) + ",")
        lines.append("    ]},")
    lines.append("]")
    (GAME / "levels.py").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
