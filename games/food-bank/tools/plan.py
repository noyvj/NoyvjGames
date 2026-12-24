"""Food Bank -- the planner: finds the cheapest plan that gives every household a Full box, or says there is none.

A depth-first search with pruning. For each household and each open day it lists the boxes that meet every need and want, written as "which donated
units it takes" and "what is left to buy". It then places the households one by one (fewest choices first), keeping the van, the donated stock and
the money that has arrived by each day, and never searches the same position twice from a worse place. Dev tool: the page never loads it."""

import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import foods  # noqa: E402
import households  # noqa: E402
import model  # noqa: E402


def options(week, family, day):
    """[(lot use vector, shop cost, box)]: every way of filling a Full box on `day` that no other way beats. A knapsack over the foods: the state is
    how much of each need is met and which donated units are taken."""
    house = households.BY_ID[family["id"]]
    lots = week["lots"]
    need = [family["need"][g] for g in foods.CORE]
    wants = list(family["wants"])
    start = (0, 0, 0, 0, (0,) * len(lots))
    states = {start: (0, ())}
    for food in foods.ORDER:
        entry = foods.BY_ID[food]
        if foods.blocked(house, entry):
            continue
        gives = [w for w in wants if w in entry["wants"]]
        group = foods.CORE.index(entry["group"]) if entry["group"] in foods.CORE else None
        most = 0
        if group is not None:
            most = -(-need[group] // entry["portions"])
        if gives:
            most = max(most, 1)
        if not most:
            continue
        here = [i for i, (f, _q, arrive, until) in enumerate(lots) if f == food and arrive <= day <= until]
        after = dict(states)
        for key, (cost, box) in states.items():
            for k in range(1, most + 1):
                have = list(key[:3])
                if group is not None:
                    have[group] = min(need[group], have[group] + k * entry["portions"])
                mask = key[3]
                for w in gives:
                    mask |= 1 << wants.index(w)
                for use in itertools.product(*[range(min(k, lots[i][1]) + 1) for i in here]):
                    if sum(use) > k:
                        continue
                    vector = list(key[4])
                    for i, n in zip(here, use):
                        vector[i] += n
                    new = (have[0], have[1], have[2], mask, tuple(vector))
                    price = cost + entry["price"] * (k - sum(use))
                    if new not in after or price < after[new][0]:
                        after[new] = (price, box + (food,) * k)
        states = after
    full = (need[0], need[1], need[2], (1 << len(wants)) - 1)
    rows = sorted((cost, sum(key[4]), key[4], box) for key, (cost, box) in states.items() if key[:4] == full)
    kept = []
    for cost, _n, vector, box in rows:
        if not any(all(a <= b for a, b in zip(v, vector)) for v, _c, _b in kept):
            kept.append((vector, cost, box))
    return kept


def shared_only(week, choices):
    """A donated lot that only one household can use is simply used: drop the options that leave some of it on the shelf for nobody."""
    users = [set() for _ in week["lots"]]
    for at, (_family, rows) in enumerate(choices):
        for _cost, _day, vector, _box in rows:
            for i, n in enumerate(vector):
                if n:
                    users[i].add(at)
    out = []
    for at, (family, rows) in enumerate(choices):
        best = {}
        for cost, day, vector, box in rows:
            key = (day, tuple(n for i, n in enumerate(vector) if len(users[i]) > 1))
            score = (cost, -sum(vector))
            if key not in best or score < best[key][0]:
                best[key] = (score, (cost, day, vector, box))
        out.append((family, [row for _score, row in best.values()]))
    return out


def shadow_prices(week, choices, rounds=200):
    """A price on each donated unit (between nothing and its shop price) that makes "everyone picks for themselves, then pays for the shared stock"
    as high as possible. Any such prices give a true lower bound on the cheapest plan."""
    stock = [lot[1] for lot in week["lots"]]
    top = [foods.BY_ID[lot[0]]["price"] for lot in week["lots"]]
    prices = [0.0] * len(stock)
    best = (-1.0, list(prices))
    for turn in range(rounds):
        value = -sum(p * q for p, q in zip(prices, stock))
        taken = [0] * len(stock)
        for _family, rows in choices:
            score, vector = min((cost + sum(p * u for p, u in zip(prices, vector)), vector) for cost, _day, vector, _box in rows)
            value += score
            for i, n in enumerate(vector):
                taken[i] += n
        if value > best[0]:
            best = (value, list(prices))
        step = 0.8 / (1 + turn / 12.0)
        prices = [min(top[i], max(0.0, prices[i] + step * (taken[i] - stock[i]))) for i in range(len(stock))]
    return best[1]


def solve(week, limit=None):
    """(cost, plan) for the cheapest plan that gives everyone a Full box, or None. `limit` caps the cost looked for."""
    choices = []
    for family in week["families"]:
        rows = []
        for day in sorted(family["days"]):
            rows += [(cost, day, vector, box) for vector, cost, box in options(week, family, day)]
        if not rows:
            return None
        choices.append((family, rows))
    choices = shared_only(week, choices)
    prices = shadow_prices(week, choices)

    def reduced(row):
        return row[0] + sum(p * u for p, u in zip(prices, row[2]))

    choices.sort(key=lambda c: (len(c[1]), c[0]["id"]))
    tables, floors = [], []
    for family, rows in choices:
        ranked = sorted(((reduced(r), r[0], -sum(r[2]), r[1], r[2], r[3]) for r in rows))
        tables.append((family, ranked))
        floors.append(ranked[0][0])
    after = [sum(floors[i:]) for i in range(len(floors) + 1)]
    best = [limit + 1 if limit is not None else 10 ** 9, None]
    load = [0] * 7
    spend = [0] * 7
    plan = {}
    seen = {}

    def beaten(at, left, total):
        running, prefix = 0, []
        for n in spend:
            running += n
            prefix.append(running)
        rows = seen.setdefault((at, left, tuple(load)), [])
        if any(t <= total and all(a <= b for a, b in zip(p, prefix)) for t, p in rows):
            return True
        rows.append((total, prefix))
        return False

    def place(at, left, total):
        if at == len(tables):
            if total < best[0]:
                best[0] = total
                best[1] = {h: {"day": v["day"], "items": list(v["items"])} for h, v in plan.items()}
            return
        held = sum(p * n for p, n in zip(prices, left))
        # costs are whole numbers, so a bound can be rounded up
        if total + after[at] - held > best[0] - 1 + 1e-6 or beaten(at, left, total):
            return
        family, rows = tables[at]
        for score, cost, _n, day, vector, box in rows:
            if total + score - held + after[at + 1] > best[0] - 1 + 1e-6:
                break
            if any(u > have for u, have in zip(vector, left)):
                continue
            if total + cost >= best[0]:
                continue
            van = family["days"][day] == "van"
            if van and load[day - 1] >= week["van"]:
                continue
            spend[day - 1] += cost
            if not model.short_day(week, spend):
                if van:
                    load[day - 1] += 1
                plan[family["id"]] = {"day": day, "items": box}
                place(at + 1, tuple(have - u for u, have in zip(vector, left)), total + cost)
                del plan[family["id"]]
                if van:
                    load[day - 1] -= 1
            spend[day - 1] -= cost

    place(0, tuple(lot[1] for lot in week["lots"]), 0)
    return None if best[1] is None else (best[0], best[1])


if __name__ == "__main__":
    import weeks
    for wid in sys.argv[1:] or weeks.ORDER:
        week = weeks.BY_ID[wid]
        print(wid, solve(week))
