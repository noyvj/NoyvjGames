"""Dev tool: every legal plan of a valley, tried one by one (not loaded by the page).

    python3 tools/plans.py            a table of all 36 valleys: fair share outcomes, cheapest common ground and fair share plans
    python3 tools/plans.py v07        the same for one valley

A bought channel is tried at 10..100 percent (a channel left at 0 does nothing but cost money, so it is never better than not buying it). Plans with the
same purchases that move exactly the same water in both years count as one outcome.
"""

import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import model  # noqa: E402


def dial_sets(channels):
    """Every dial setting for the bought channels, fork by fork (no fork above 100 percent)."""
    forks = {}
    for cid, start, _to, _cap, _cost in channels:
        forks.setdefault(start, []).append(cid)
    groups = []
    for ids in forks.values():
        options = []
        for values in itertools.product(range(model.STEP, 101, model.STEP), repeat=len(ids)):
            if sum(values) <= 100:
                options.append(tuple(zip(ids, values)))
        groups.append(options)
    for combo in itertools.product(*groups):
        yield {cid: value for group in combo for cid, value in group}


def purchase_sets(valley):
    table = model.costs(valley)
    items = list(table)
    cap = model.limit(valley["budget"])
    for size in range(len(items) + 1):
        for buy in itertools.combinations(items, size):
            if sum(table[i] for i in buy) <= cap:
                yield list(buy)


def all_plans(valley):
    for buy in purchase_sets(valley):
        channels = [c for c in valley["channels"] if c[0] in buy]
        for dials in dial_sets(channels):
            yield {"buy": buy, "dials": dials}


def _rank(valley, plan):
    """Cheapest first, then fewest items, then the gentlest dials, then by name, so "the cheapest plan" is one plan."""
    return (model.cost(valley, plan["buy"]), len(plan["buy"]), sum(plan["dials"].values()), sorted(plan["buy"]), sorted(plan["dials"].items()))


def survey(valley):
    """{"fair": number of fair share outcomes, "common": cheapest common ground plan or None, "fair_plan": cheapest fair share plan,
    "lopsided": a plan with the town Content and another voice Troubled, "both": bool, "cheap": bool}"""
    outcomes, best_common, best_fair, lopsided, both, cheap = set(), None, None, None, False, False
    for plan in all_plans(valley):
        result = model.judge(valley, plan)
        voices = result["voices"]
        if lopsided is None and voices["town"]["normal"] == model.CONTENT and any(v["normal"] == model.TROUBLED for v in voices.values()):
            lopsided = plan
        if result["stamp"] < model.COMMON:
            continue
        rank = _rank(valley, plan)
        if best_common is None or rank < best_common[0]:
            best_common = (rank, plan)
        if result["stamp"] < model.FAIR:
            continue
        if best_fair is None or rank < best_fair[0]:
            best_fair = (rank, plan)
        outcomes.add((tuple(sorted(plan["buy"])), tuple(tuple(sorted(model.flow(valley, plan["buy"], plan["dials"], y)[1].items())) for y in model.YEARS)))
        both = both or result["both"]
        cheap = cheap or result["cost"] * 5 <= valley["budget"] * 4
    return {"fair": len(outcomes), "common": best_common and best_common[1], "fair_plan": best_fair and best_fair[1], "lopsided": lopsided,
            "both": both, "cheap": cheap}


def main(argv):
    import valleys
    for valley in valleys.ALL:
        if len(argv) > 1 and valley["id"] != argv[1]:
            continue
        s = survey(valley)
        print("%s %-18s fair=%-3d both=%-5s cheap=%-5s common=%s fair_plan=%s" % (
            valley["id"], valley["name"], s["fair"], s["both"], s["cheap"], s["common"], s["fair_plan"]))


if __name__ == "__main__":
    main(sys.argv)
