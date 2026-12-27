"""Write levels.py. An evening has `candles`, `ring`, `rules` and `answer`. The customs are chosen from those the answer keeps until only that one
order is left, then every custom that is not needed is taken away again. Run from the game folder: python3 tools/make_levels.py."""

import json
import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
import customs  # noqa: E402

COLOURS = ["amber", "blue", "white", "rose", "moss", "violet", "gold", "silver", "russet", "teal"]
# (title, blurb, candles, ring, custom kinds allowed, table-wide kinds (one is always used), [(id, name, reward)])
CHAPTERS = [
    ("Small welcomes", "A few candles and simple customs.", 5, False, ["before", "next", "first", "last"], [],
     [("a1", "A New Neighbour", "the evening of the new neighbour"), ("a2", "First Loaf", "the first loaf supper"),
      ("a3", "A Child's Name Day", "the name day glow"), ("a4", "The Mended Roof", "the dry roof evening"), ("a5", "Home from Market", "the homecoming lamps")]),
    ("Turning seasons", "Tall and short candles keep their own customs.", 6, False, ["before", "next", "gap", "nth", "last"], ["no_tall_pair", "step", "short_first"],
     [("b1", "First Frost", "the first frost vigil"), ("b2", "Leaf Fall", "the leaf fall supper"), ("b3", "Long Night", "the long night watch"),
      ("b4", "The Thaw", "the thaw walk"), ("b5", "Seed Time", "the seed blessing of neighbours")]),
    ("Journeys", "Never light the candle next door.", 7, False, ["before", "gap", "nth", "next", "flank", "first"], ["apart"],
     [("c1", "A Long Road", "the road-wishing lamps"), ("c2", "The Ferry Crossing", "the river send-off"), ("c3", "A Late Traveller", "the window light"),
      ("c4", "Letters Home", "the letter reading"), ("c5", "The Lantern Walk", "the lantern walk")]),
    ("The round table", "Candles all the way round: the ring is closed.", 8, True, ["before", "gap", "flank", "next", "nth"], ["apart", "step"],
     [("d1", "Harvest Table", "the harvest table"), ("d2", "The Quiet Hour", "the quiet hour"), ("d3", "For Old Friends", "the old friends' evening"),
      ("d4", "The Caretaker's Night", "the caretaker's lamps"), ("d5", "Wenna's Rest", "the night Wenna slept")]),
]


def candidates(rng, evening, answer, kinds):
    n = len(answer)
    at = {p: i for i, p in enumerate(answer)}
    out = []
    for a in range(n):
        for kind in ("first", "last", "flank"):
            out.append({"t": kind, "a": a})
        if 0 < at[a] < n - 1:
            out.append({"t": "nth", "a": a, "n": at[a] + 1})
        for b in range(n):
            if a != b:
                out.append({"t": "before", "a": a, "b": b})
                out.append({"t": "next", "a": a, "b": b})
                if a < b and 1 <= abs(at[a] - at[b]) - 1 <= 3:
                    out.append({"t": "gap", "a": a, "b": b, "k": abs(at[a] - at[b]) - 1})
    out = [r for r in out if r["t"] in kinds and customs.judge(evening, r, answer) == "kept"]
    rng.shuffle(out)
    return out


def make(rng, count, ring, kinds, table):
    for _ in range(3000):
        names = rng.sample(COLOURS, count)
        candles = [{"name": n, "height": rng.choice((1, 2, 3))} for n in names]
        evening = {"candles": candles, "ring": ring, "rules": []}
        answer = rng.sample(range(count), count)
        if table:
            wide = {"t": rng.choice(table)}
            if customs.judge(evening, wide, answer) != "kept":
                continue
            evening["rules"].append(wide)
        pool = candidates(rng, evening, answer, kinds)
        pins = 0
        for rule in pool:
            if len(customs.solutions(evening)) == 1:
                break
            if rule["t"] in ("first", "last", "nth"):
                if pins:
                    continue
                pins += 1
            before = len(customs.solutions(evening, 400))
            evening["rules"].append(rule)
            if before < 400 and len(customs.solutions(evening, 400)) == before:
                evening["rules"].pop()
        if customs.solutions(evening) != [answer]:
            continue
        for rule in list(evening["rules"][::-1]):
            rest = [r for r in evening["rules"] if r is not rule]
            if len(customs.solutions(dict(evening, rules=rest))) == 1:
                evening["rules"] = rest
        if table and not any(r["t"] in table for r in evening["rules"]):
            continue
        if not 3 <= len(evening["rules"]) <= count + 1:
            continue
        rng.shuffle(evening["rules"])
        evening["answer"] = answer
        return evening
    raise SystemExit("no evening found")


def main():
    rng = random.Random(7421)
    chapters = []
    for title, blurb, count, ring, kinds, table, metas in CHAPTERS:
        out = []
        for lid, name, reward in metas:
            evening = make(rng, count, ring, kinds, table)
            out.append(dict(evening, id=lid, name=name, reward=reward, note=""))
            print(lid, flush=True)
        chapters.append({"title": title, "blurb": blurb, "levels": out})
    body = '"""Written by tools/make_levels.py; do not edit by hand."""\n\nimport json\n\nCHAPTERS = json.loads(r"""\n%s\n""")\n'
    rows = ",\n".join('{"title": %s, "blurb": %s, "levels": [\n%s]}' % (json.dumps(c["title"]), json.dumps(c["blurb"]),
                      ",\n".join(json.dumps(lv, separators=(",", ":")) for lv in c["levels"])) for c in chapters)
    (GAME / "levels.py").write_text(body % ("[" + rows + "]"), encoding="utf-8")


if __name__ == "__main__":
    main()
