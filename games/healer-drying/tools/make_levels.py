"""Write levels.py. A loft has `rows`, `cols`, `window` (light per row), `vent` (air per column), `beam` hooks, `herbs` ({"name", "shade", "bulk",
"light" [low, high], "air" least, "strong"}) and `answer`: one content arrangement. Levels are kept only if the whole search finds few
arrangements and the herbs really get in one another's way. Run from the game folder: python3 tools/make_levels.py."""

import json
import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
import loft  # noqa: E402

NAMES = ["silverleaf", "fog mint", "dusk nettle", "candlewort", "moss balm", "heron comb", "sleepy sorrel", "lantern dock", "hushweed",
         "greywillow", "ember tips", "frost frond", "owl clover", "bell moss", "river plume", "soft thistle"]
# (title, blurb, rows, cols, herbs, beams, strong herbs, use air, most arrangements, [(id, name, reward)])
CHAPTERS = [
    ("Spring racks", "Small lofts: mind the light from the window.", 3, 3, 4, 0, 0, False, 3,
     [("a1", "The First Rafter", "a bundle of spring leaves"), ("a2", "Over the Door", "a doorway garland"), ("a3", "The Low Beam", "a beam posy"),
      ("a4", "By the Kettle", "a kettle-side sachet"), ("a5", "Wenna's Corner", "Wenna's blue ribbon bundle")]),
    ("Summer draughts", "Now the floor vent matters too.", 3, 4, 5, 0, 0, True, 3,
     [("b1", "Open Shutters", "a sunny bundle"), ("b2", "The Long Rafter", "a long-rafter string"), ("b3", "Warm Evening", "an evening posy"),
      ("b4", "Two Windows Down", "a twine of seed heads"), ("b5", "The Busy Week", "a market-day bunch")]),
    ("Autumn harvest", "Strong-smelling herbs must not hang side by side.", 4, 4, 7, 0, 2, True, 4,
     [("c1", "First Baskets", "a basket of dried stems"), ("c2", "Rain Outside", "a rainy-day bundle"), ("c3", "The Smoky Hook", "a smoke-scented braid"),
      ("c4", "Apple Weather", "an autumn wreath"), ("c5", "Last of the Sun", "an amber bundle")]),
    ("Winter stores", "Old beams get in the way, and every hook counts.", 4, 4, 8, 2, 2, True, 4,
     [("d1", "Snow on the Sill", "a frost-day sachet"), ("d2", "The Crooked Beam", "a crooked-beam string"), ("d3", "Short Days", "a midwinter bunch"),
      ("d4", "Deep Stores", "a cellar keeper's bundle"), ("d5", "The Full Loft", "the healer's winter wreath")]),
]


def make(rng, rows, cols, count, beams, strong, use_air, most):
    for attempt in range(4000):
        window = sorted((rng.choice((2, 3, 3, 4)) for _ in range(rows)), reverse=True)
        vent = [rng.choice((1, 2, 2, 3)) if use_air else 0 for _ in range(cols)]
        beam = sorted(rng.sample(range(rows * cols), beams))
        names = rng.sample(NAMES, count)
        herbs = [{"name": n, "shade": rng.choice((0, 1, 1, 2)), "bulk": rng.choice((0, 1, 1)) if use_air else 0, "light": [0, 9], "air": 0,
                  "strong": i < strong} for i, n in enumerate(names)]
        level = {"rows": rows, "cols": cols, "window": window, "vent": vent, "beam": beam, "herbs": herbs}
        spots = rng.sample([s for s in range(rows * cols) if s not in beam], count)
        for i, herb in enumerate(herbs):
            if herb["strong"] and any(herbs[j]["strong"] and spots[j] in loft.neighbours(level, spots[i]) for j in range(i)):
                break
        else:
            shaded = 0
            for i, herb in enumerate(herbs):
                got, breath = loft.light(level, spots, spots[i]), loft.air(level, spots, spots[i])
                slack = rng.choice((0, 0, 1)) if count < 6 else 0
                herb["light"] = [max(0, got - (slack if rng.random() < 0.5 else 0)), got + (slack if rng.random() < 0.5 else 0)]
                herb["air"] = breath if use_air and (count >= 6 or rng.random() < 0.8) else 0
                shaded += got < window[spots[i] // cols]
            if shaded < 2:
                continue
            if use_air and sum(h["air"] > 0 for h in herbs) < 2:
                continue
            found = loft.solutions(level, most + 1)
            if 1 <= len(found) <= most:
                level["answer"] = spots
                return level
    raise SystemExit("no loft found for %d herbs" % count)


def main():
    rng = random.Random(4106)
    chapters = []
    for title, blurb, rows, cols, count, beams, strong, use_air, most, metas in CHAPTERS:
        out = []
        for n, (lid, name, reward) in enumerate(metas):
            level = make(rng, rows, cols, count + (1 if n >= 3 and rows * cols > 9 else 0), beams, strong, use_air, most)
            out.append(dict(level, id=lid, name=name, reward=reward, note=""))
            print(lid, flush=True)
        chapters.append({"title": title, "blurb": blurb, "levels": out})
    body = '"""Written by tools/make_levels.py; do not edit by hand."""\n\nimport json\n\nCHAPTERS = json.loads(r"""\n%s\n""")\n'
    rows = ",\n".join('{"title": %s, "blurb": %s, "levels": [\n%s]}' % (json.dumps(c["title"]), json.dumps(c["blurb"]),
                      ",\n".join(json.dumps(lv, separators=(",", ":")) for lv in c["levels"])) for c in chapters)
    (GAME / "levels.py").write_text(body % ("[" + rows + "]"), encoding="utf-8")


if __name__ == "__main__":
    main()
