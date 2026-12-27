"""Write levels.py. A dream has `signs`, `knots`, `depth` and `answer`. A random set of threads that never cross is drawn first, the signs are read
from it, and knots are tied until only that one way of settling is left; knots that are not needed are untied again. Run from the game folder:
python3 tools/make_levels.py."""

import json
import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
import threads  # noqa: E402

SIGNS = ["moon", "leaf", "key", "bell", "boat", "shell", "star", "cup"]
# (title, blurb, threads, kinds of sign, depth, [(id, name, reward)])
CHAPTERS = [
    ("Light sleep", "Five pairs, one of each sign: choose the side.", 5, 5, None,
     [("a1", "The Ferry Child", "the ferry child's quiet night"), ("a2", "The Night Baker", "the baker's lie-in"), ("a3", "A Shy Shepherd", "the shepherd's rest"),
      ("a4", "The Lamp Lighter", "a lamp lighter's morning sleep"), ("a5", "Old Teasel", "Teasel's snore")]),
    ("Twice over", "Signs come four at a time: choose which is the twin.", 6, 3, None,
     [("b1", "The Twin Fishers", "the fishers' calm night"), ("b2", "A Travelling Fiddler", "the fiddler's silence"), ("b3", "The Miller", "the miller's deep sleep"),
      ("b4", "A Young Carter", "the carter's long nap"), ("b5", "The Bell Keeper", "the bell keeper's hush")]),
    ("Tangled", "Seven threads to find room for.", 7, 4, None,
     [("c1", "A Quiet Scholar", "the scholar's closed book"), ("c2", "The Marsh Guide", "the guide's dry dream"), ("c3", "Two Coats Tom", "Tom's warm night"),
      ("c4", "The Potter", "the potter's still wheel"), ("c5", "A Late Guest", "the late guest's soft bed")]),
    ("Deep water", "Eight threads, never more than two deep on a side.", 8, 4, 2,
     [("d1", "The Hill Family", "the hill family's quiet house"), ("d2", "A Night Watcher", "the watcher's relief"), ("d3", "The Charcoal Burner", "the burner's cool sleep"),
      ("d4", "The Caretaker", "the caretaker's first dream"), ("d5", "Wenna", "Wenna's own good night")]),
]


def random_threads(rng, n, depth):
    for _ in range(200000):
        places = rng.sample(range(2 * n), 2 * n)
        out = sorted([min(places[i], places[i + 1]), max(places[i], places[i + 1]), rng.randint(0, 1)] for i in range(0, 2 * n, 2))
        if any(threads.crosses(x, y) for i, x in enumerate(out) for y in out[i + 1:]):
            continue
        if threads.too_deep({"signs": [""] * (2 * n), "depth": depth}, out):
            continue
        if sum(b - a == 1 for a, b, _ in out) > (1 if depth is None else 2):
            continue
        # threads on opposite sides should weave past each other
        weave = sum(a < c < b < d or c < a < d < b for i, (a, b, s) in enumerate(out) for c, d, t in out[i + 1:] if s != t)
        if weave >= n // 2 - (depth is not None) and 2 <= sum(s for _, _, s in out) <= n - 2:
            return out
    raise SystemExit("no threads found")


def make(rng, n, kinds, depth):
    for _ in range(600):
        answer = random_threads(rng, n, depth)
        counts = [n // kinds + (1 if i < n % kinds else 0) for i in range(kinds)]
        words = [w for w, k in zip(rng.sample(SIGNS, kinds), counts) for _ in range(k)]
        rng.shuffle(words)
        signs = [""] * (2 * n)
        for (a, b, _), word in zip(answer, words):
            signs[a] = signs[b] = word
        dream = {"signs": signs, "knots": [], "depth": depth}
        spare = [[side, gap] for side in (0, 1) for gap in range(2 * n - 1) if not any(t[2] == side and threads.covers(t, gap) for t in answer)]
        rng.shuffle(spare)
        while True:
            other = [s for s in threads.solutions(dream) if s != answer]
            if not other:
                break
            knot = next((k for k in spare if any(t[2] == k[0] and threads.covers(t, k[1]) for t in other[0])), None)
            if knot is None:
                break
            spare.remove(knot)
            dream["knots"].append(knot)
        if threads.solutions(dream) != [answer]:
            continue
        for knot in list(dream["knots"][::-1]):
            rest = [k for k in dream["knots"] if k != knot]
            if len(threads.solutions(dict(dream, knots=rest))) == 1:
                dream["knots"] = rest
        if not 1 <= len(dream["knots"]) <= n:
            continue
        if depth is not None and len(threads.solutions(dict(dream, depth=None))) < 2:
            continue                  # the depth limit must matter
        dream["knots"].sort()
        dream["answer"] = answer
        return dream
    raise SystemExit("no dream found")


def main():
    rng = random.Random(9644)
    chapters = []
    for title, blurb, n, kinds, depth, metas in CHAPTERS:
        out = []
        for lid, name, reward in metas:
            dream = make(rng, n, kinds, depth)
            out.append(dict(dream, id=lid, name=name, reward=reward, note=""))
            print(lid, flush=True)
        chapters.append({"title": title, "blurb": blurb, "levels": out})
    body = '"""Written by tools/make_levels.py; do not edit by hand."""\n\nimport json\n\nCHAPTERS = json.loads(r"""\n%s\n""")\n'
    rows = ",\n".join('{"title": %s, "blurb": %s, "levels": [\n%s]}' % (json.dumps(c["title"]), json.dumps(c["blurb"]),
                      ",\n".join(json.dumps(lv, separators=(",", ":")) for lv in c["levels"])) for c in chapters)
    (GAME / "levels.py").write_text(body % ("[" + rows + "]"), encoding="utf-8")


if __name__ == "__main__":
    main()
