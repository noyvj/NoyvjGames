"""Dev tool: search for valleys that keep the plan's promises and write valleys_1.py .. valleys_5.py (not loaded by the page).

    python3 tools/design.py            rewrite all five data files (seeded, so the same every time; a few minutes)

For each valley it draws a shape (which channels and parts exist), sizes and prices from a seeded generator, works out what every possible plan gives
each voice, then looks for needs and a budget that make the valley fair: a Fair share plan exists, there are not too many of them, the empty map is not
Settled, and a plan that pleases only the town leaves someone else Troubled. tests/test_valleys.py proves the written files with tools/plans.py.
"""

import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
sys.path.insert(0, str(GAME / "tools"))

import model  # noqa: E402
import plans  # noqa: E402

NAMES = (
    ("Spring Hollow", "Willow Ford", "Stone Steps", "Hawthorn Bend", "Kettle Dip", "Alder Row", "Teal Crossing"),
    ("Apple Reach", "Pear Lane", "Plum Meadow", "Quince Yard", "Cherry Walk", "Damson Rise", "Medlar Field", "Orchard Gate"),
    ("Bittern Pool", "Sedge Flats", "Heron Stand", "Rushy Ditch", "Dragonfly Mere", "Frog Chorus", "Marshwater End"),
    ("Otter Run", "Long Meander", "Salmon Leap", "Lantern Quay", "Miller's Weir", "Two Bridges", "River's Tail"),
    ("Cracked Clay", "Dust Orchard", "Lark's Thirst", "Bare Hills", "Last Pool", "Cloudless Month", "Teal Again"),
)


def shape(chapter, number, rng):
    """(order, next, channels [(id, from, to)], parts [(id, kind, place)]) for one valley."""
    pick = number % 3
    if chapter == 0:
        if number < 2:
            return ["spring", "f1", "end"], {"spring": "f1", "f1": "end"}, [("a", "f1", "town"), ("b", "f1", "town")], [("filter", "filter", None)] + (
                [("wellt", "well", "town")] if number == 1 else [])
        if pick == 0:
            return ["spring", "f1", "f2", "end"], {"spring": "f1", "f1": "f2", "f2": "end"}, [("a", "f1", "town"), ("b", "f2", "town")], [
                ("filter", "filter", None), ("wellt", "well", "town")]
        return ["spring", "f1", "end"], {"spring": "f1", "f1": "end"}, [("a", "f1", "town"), ("b", "f1", "town")], [
            ("filter", "filter", None), ("wellt", "well", "town")]
    if chapter == 1:
        parts = [("filter", "filter", None), ("wellt", "well", "town"), ("wellf", "well", "farm")]
        if number == 0:
            return ["spring", "f1", "end"], {"spring": "f1", "f1": "end"}, [("a", "f1", "town"), ("b", "f1", "farm")], parts[:2]
        if pick == 0:
            return ["spring", "f1", "j", "f2", "end"], {"spring": "f1", "f1": "f2", "j": "f2", "f2": "end"}, [
                ("m", "f1", "j"), ("a", "j", "town"), ("b", "j", "farm"), ("c", "f2", "farm2")], parts[:2]
        if pick == 1:
            return ["spring", "f1", "f2", "end"], {"spring": "f1", "f1": "f2", "f2": "end"}, [
                ("a", "f1", "town"), ("b", "f1", "farm"), ("c", "f2", "farm2")], parts
        return ["spring", "f1", "f2", "end"], {"spring": "f1", "f1": "f2", "f2": "end"}, [
            ("a", "f1", "farm"), ("b", "f2", "town"), ("c", "f2", "farm2")], parts
    wells = [("filter", "filter", None), ("wellt", "well", "town"), ("wellf", "well", "farm")]
    if chapter in (2, 3):
        if pick == 0:
            return ["spring", "f1", "marsh", "end"], {"spring": "f1", "f1": "marsh", "marsh": "end"}, [
                ("a", "f1", "town"), ("b", "f1", "farm"), ("c", "marsh", "farm2")], wells
        if pick == 1:
            return ["spring", "f1", "j", "marsh", "end"], {"spring": "f1", "f1": "marsh", "j": "marsh", "marsh": "end"}, [
                ("m", "f1", "j"), ("a", "j", "town"), ("b", "j", "farm"), ("c", "marsh", "farm2")], wells[:2]
        return ["spring", "f1", "marsh", "f2", "end"], {"spring": "f1", "f1": "marsh", "marsh": "f2", "f2": "end"}, [
            ("a", "f1", "town"), ("b", "f1", "farm"), ("c", "f2", "town"), ("d", "f2", "farm2")], wells[:2]
    res = [("res", "reservoir", "spring" if number % 2 else "f1")]
    if pick == 0:
        return ["spring", "f1", "marsh", "end"], {"spring": "f1", "f1": "marsh", "marsh": "end"}, [
            ("a", "f1", "town"), ("b", "f1", "farm"), ("c", "marsh", "farm2")], wells + res
    if pick == 1:
        return ["spring", "f1", "j", "marsh", "end"], {"spring": "f1", "f1": "marsh", "j": "marsh", "marsh": "end"}, [
            ("m", "f1", "j"), ("a", "j", "town"), ("b", "j", "farm"), ("c", "marsh", "farm2")], wells[:2] + res
    return ["spring", "f1", "marsh", "f2", "end"], {"spring": "f1", "f1": "marsh", "marsh": "f2", "f2": "end"}, [
        ("a", "f1", "town"), ("b", "f1", "farm"), ("c", "f2", "farm2")], wells + res


def draw(chapter, number, rng):
    """A valley with random sizes and prices; needs and budget still to be found."""
    order, nxt, channels, parts = shape(chapter, number, rng)
    supply = rng.choice((20,) if chapter == 0 else (20, 20, 24, 30))
    if chapter == 4:
        dry = supply // 2
    else:
        low, high = ((0.6, 0.8), (0.6, 0.75), (0.6, 0.75), (0.6, 0.7))[chapter]
        dry = int(supply * rng.uniform(low, high))
    out_channels = []
    for cid, start, to in channels:
        cap = rng.choice((6, 8, 10, 12, 14, supply))
        price = rng.randint(2, 4) if cap <= 8 else rng.randint(3, 6)
        out_channels.append((cid, start, to, cap, price))
    out_parts = []
    for pid, kind, place in parts:
        if kind == "filter":
            out_parts.append((pid, kind, rng.randint(2, 3)))
        elif kind == "well":
            out_parts.append((pid, kind, place, rng.randint(2, 5), rng.randint(1, 3), rng.randint(3, 6)))
        else:
            out_parts.append((pid, kind, place, rng.randint(1, 3), rng.randint(4, 8), rng.randint(5, 8)))
    return {"order": order, "next": nxt, "channels": tuple(out_channels), "parts": tuple(out_parts), "supply": supply, "dry": dry,
            "needs": {}, "budget": 1000}


def voice_keys(chapter):
    return (("town",), ("town", "farm"), ("town", "farm", "wild"), ("town", "farm", "wild", "down"), ("town", "farm", "wild", "down"))[chapter]


def table(valley, keys):
    """For every plan: (cost, bought set, normal measures, dry measures, water signature)."""
    rows = []
    for plan in plans.all_plans(valley):
        buy = plan["buy"]
        a, ta = model.flow(valley, buy, plan["dials"], "normal")
        d, td = model.flow(valley, buy, plan["dials"], "dry")
        rows.append((model.cost(valley, buy), frozenset(buy), tuple(model.measure(valley, k, buy, a) for k in keys),
                     tuple(model.measure(valley, k, buy, d) for k in keys), (tuple(ta.values()), tuple(td.values())), plan))
    return rows


def wanted_outcomes(chapter, number):
    """How few Fair share outcomes this valley should have: looser at the start of a chapter, tight at the end."""
    size = len(NAMES[chapter])
    top = (40, 24, 16, 14, 12)[chapter]
    return max(3, int(top - (top - 3) * number / (size - 1)))


def try_needs(valley, rows, keys, needs, chapter, number):
    nears = [model.near(n) for n in needs]
    want = [n for n in needs]
    fair_rows = [r for r in rows if all(h >= n for h, n in zip(r[2], want)) and all(h >= n for h, n in zip(r[3], nears))]
    if not fair_rows:
        return None
    cheapest_fair = min(r[0] for r in fair_rows)
    budget = cheapest_fair
    while budget - model.spare(budget) < cheapest_fair:
        budget += 1
    budget += (1 if number < 2 else 0)
    if sum(model.costs(valley).values()) <= budget:
        return None
    cap = model.limit(budget)
    fair = [r for r in fair_rows if r[0] <= budget - model.spare(budget)]
    outcomes = {(r[1], r[4]) for r in fair}
    if not 1 <= len(outcomes) <= wanted_outcomes(chapter, number):
        return None
    common = [r for r in rows if r[0] <= budget and all(h >= n for h, n in zip(r[2], nears)) and all(h >= n for h, n in zip(r[3], nears))]
    best = min(common, key=lambda r: (r[0], len(r[1])))
    if len(best[1]) < (2, 3, 3, 3, 4)[chapter] - (1 if number < 2 else 0):
        return None
    # the trade-off is real: some affordable or borrowed plan gives the town all it wants and leaves another voice Troubled
    lop = any(r[2][0] >= want[0] and r[0] <= cap and (r[0] > budget or any(h < n for h, n in zip(r[2][1:], nears[1:]))) for r in rows)
    if not lop:
        return None
    # every voice bites: without it, a cheaper common ground plan would exist, or many more fair outcomes
    for i in range(1, len(keys)):
        others = [r for r in rows if r[0] <= budget - model.spare(budget) and all(h >= n for j, (h, n) in enumerate(zip(r[2], want)) if j != i)
                  and all(h >= n for j, (h, n) in enumerate(zip(r[3], nears)) if j != i)]
        if len({(r[1], r[4]) for r in others}) <= len(outcomes):
            return None
    used = set(best[1])
    if chapter == 4 and "res" not in used:
        return None
    return budget, len(outcomes), len(best[1])


RANGES = {"town": (4, 10), "farm": (5, 16), "wild": (3, 10), "down": (3, 12)}


def design(chapter, number, seed_text, used):
    rng = random.Random(seed_text)
    keys = voice_keys(chapter)
    for attempt in range(400):
        valley = draw(chapter, number, rng)
        rows = table(valley, keys)
        for _ in range(60):
            needs = [rng.randint(*RANGES[k]) for k in keys]
            found = try_needs(valley, rows, keys, needs, chapter, number)
            if not found:
                continue
            valley["needs"] = dict(zip(keys, needs))
            valley["budget"] = found[0]
            signature = (tuple(valley["order"]), valley["channels"], valley["parts"])
            if signature in used:
                break
            used.add(signature)
            return valley, found, attempt
    raise SystemExit("no valley found for chapter %d number %d" % (chapter + 1, number + 1))


HEADER = '''"""Water Works -- chapter %d valleys. Written by tools/design.py and proved by tests/test_valleys.py; "common" and "fair" are the cheapest Common
ground and Fair share plans (the suggestion ladder reads them)."""

VALLEYS = (
'''


def main():
    used, total = set(), 0
    for chapter, names in enumerate(NAMES):
        out = HEADER % (chapter + 1)
        for number, name in enumerate(names):
            valley, found, attempt = design(chapter, number, "water-works %d %d" % (chapter, number), used)
            total += 1
            valley = dict({"id": "v%02d" % total, "name": name, "chapter": chapter}, **valley)
            proof = plans.survey(valley)
            print("%s %-18s budget=%-3d fair=%-3d items=%d tries=%d both=%s cheap=%s" % (
                valley["id"], name, valley["budget"], proof["fair"], found[2], attempt, proof["both"], proof["cheap"]), flush=True)
            out += "    {" + ",\n     ".join(
                '"%s": %r' % (k, v) for k, v in (
                    ("id", valley["id"]), ("name", name), ("chapter", chapter), ("supply", valley["supply"]), ("dry", valley["dry"]),
                    ("order", tuple(valley["order"])), ("next", valley["next"]), ("channels", valley["channels"]),
                    ("parts", valley["parts"]), ("budget", valley["budget"]), ("needs", valley["needs"]), ("common", proof["common"]),
                    ("fair", proof["fair_plan"]))) + "},\n"
        (GAME / ("valleys_%d.py" % (chapter + 1))).write_text(out + ")\n", encoding="utf-8")


if __name__ == "__main__":
    main()
