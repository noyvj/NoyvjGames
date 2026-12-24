"""Food Bank -- makes the 36 weeks (weeks_1.py to weeks_6.py).

Dev tool, never loaded by the page. It builds each week from a fixed seed (so it writes the same files every time), asks tools/plan.py for the cheapest
plan that fills every box, sets the money a little above that, and for the starred weeks keeps trying seeds until the obvious cheapest-first plan leaves
somebody short. Run from this folder:  python3 tools/design.py"""

import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
sys.path.insert(0, str(GAME / "tools"))

import foods  # noqa: E402
import households  # noqa: E402
import model  # noqa: E402
import plan as planner  # noqa: E402

NAMES = (
    ("The First Table", "Opening Doors", "A Case of Beans", "Three Flights Up", "The Kettle Week", "Friday Boxes"),
    ("Apples in Crates", "Harvest Leftovers", "Back to School", "The Short Dates", "Marrows Everywhere", "Clocks Go Back"),
    ("First Frost", "Cold Stairwells", "The Broken Cooker", "Soup Weather", "Long Nights", "Mid-Winter"),
    ("Thin Shelves", "Seed Potatoes", "After the Thaw", "Payday Is Far", "The Rainy Van", "Blossom Week"),
    ("School Is Out", "Packed Lunches", "Hot Kitchen", "The Long Holiday", "Melting Ice", "Last Summer Week"),
    ("The Phone Rings", "Six Doors", "Van in the Shop", "The Hall Fundraiser", "Late Delivery", "The Big Week"),
)
SEASON_HOUSES = (
    ("okafor", "haddad", "reyes", "ada", "lindqvist", "santos", "kaur", "rosa"),
    ("nguyen", "petrov", "whitaker", "jin", "bello", "abara", "rosa", "kaur", "okafor", "ada"),
    ("june", "yusuf", "priya", "dana", "marek", "lindqvist", "haddad", "bello", "reyes"),
    ("moreau", "petrov", "nguyen", "santos", "jin", "marek", "okafor", "june", "abara", "priya"),
    ("santos", "bello", "whitaker", "abara", "ada", "okafor", "reyes", "moreau", "rosa", "petrov", "nguyen"),
    tuple(h["id"] for h in households.HOUSEHOLDS),
)
FAMILY_COUNT = (3, 4, 4, 5, 5, 6)
WANTS = {
    "okafor": ("lunch", "breakfast"), "haddad": ("breakfast", "treat"), "nguyen": ("lunch", "treat"), "rosa": ("lunch", "breakfast"),
    "kaur": ("breakfast", "treat"), "bello": ("lunch", "milk"), "june": ("treat", "lunch"), "petrov": ("breakfast", "lunch"),
    "lindqvist": ("soft", "milk"), "reyes": ("baby", "milk"), "yusuf": ("breakfast", "treat"), "priya": ("lunch", "milk"),
    "whitaker": ("lunch", "treat"), "dana": ("milk", "breakfast"), "moreau": ("soft", "milk"), "jin": ("breakfast", "milk"),
    "ada": ("lunch", "treat"), "santos": ("baby", "soft"), "marek": ("treat", "breakfast"), "abara": ("treat", "lunch"),
}
CHILDREN = {"okafor", "nguyen", "rosa", "bello", "petrov", "reyes", "whitaker", "moreau", "ada", "santos", "abara"}
WANT_COUNT = ((0, 1), (1, 1), (1, 1), (1, 2), (1, 2), (1, 2))
VAN = (2, 2, 2, 2, 2, 2)
LOTS = (5, 7, 6, 5, 7, 9)
SLACK = (0.30, 0.22, 0.16, 0.12, 0.12, 0.04)
VOLUNTEER_ORDER = ("nell", "omar", "bea", "kofi")
DONATABLE = ("rice", "pasta", "bread", "potatoes", "oats", "cereal", "gfpasta", "ricecakes", "beans", "lentils", "eggs", "tuna", "pbutter",
             "cheese", "tofu", "halalchicken", "carrots", "apples", "bananas", "tomatoes", "soup", "salad", "applesauce", "peas",
             "milk", "soymilk", "babyfood", "jam", "biscuits", "juice", "yoghurt", "hummus")
SHORT_LIFE = {"bread": 2, "salad": 2, "bananas": 2, "eggs": 3, "milk": 2, "yoghurt": 2, "hummus": 2, "cheese": 3, "tofu": 3,
              "halalchicken": 2, "apples": 4, "soymilk": 6}


def need_for(people, rng):
    base = {1: (1, 1, 1), 2: (2, 1, 1), 3: (2, 2, 1), 4: (2, 2, 2), 5: (3, 2, 2)}[people]
    return dict(zip(foods.CORE, base))


def allowed_by_someone(families, food):
    return any(not foods.blocked(households.BY_ID[f["id"]], foods.BY_ID[food]) for f in families)


def starred(season, number):
    return (1 <= season <= 4 and number >= 3) or season == 5


def make(season, number, seed, houses):
    rng = random.Random(seed)
    count = FAMILY_COUNT[season]
    if season == 3 and number < 2:
        count = 4
    families = []
    for hid in houses[:count]:
        low, high = WANT_COUNT[season]
        pool = list(WANTS[hid])
        rng.shuffle(pool)
        wants = pool[:rng.randint(low, high)]
        if season == 4 and hid in CHILDREN and "lunch" not in wants and not foods.blocked(households.BY_ID[hid], foods.BY_ID["ricecakes"]):
            wants = ["lunch"] + wants[:1]
        days = sorted(rng.sample(range(1, 8), rng.choice((2, 2, 3))))
        modes = {d: "van" for d in days}
        if rng.random() < (0.55 if season else 0.35):
            modes[rng.choice(days)] = "collect"
        families.append({"id": hid, "need": need_for(households.BY_ID[hid]["people"], rng), "wants": sorted(wants), "days": modes})
    lots = []
    pool = [f for f in DONATABLE if allowed_by_someone(families, f)]
    weights = [3 if foods.BY_ID[f]["group"] != "extra" else 1 for f in pool]
    used = set()
    tries = 0
    while len(lots) < LOTS[season] and tries < 300:
        tries += 1
        food = rng.choices(pool, weights)[0]
        if food in used:
            continue
        arrive = rng.randint(1, 5)
        life = SHORT_LIFE.get(food, 7)
        if season == 1:
            life = min(life, 3)
        until = min(7, arrive + life)
        if not any(any(arrive <= d <= until for d in f["days"]) and not foods.blocked(households.BY_ID[f["id"]], foods.BY_ID[food])
                   for f in families):
            continue
        used.add(food)
        lots.append([food, rng.choice((1, 2, 2, 3)), arrive, until])
    lots.sort(key=lambda lot: (lot[2], foods.ORDER.index(lot[0])))
    return {"id": "w%02d" % (season * 6 + number + 1), "season": season, "name": NAMES[season][number],
            "volunteer": VOLUNTEER_ORDER[(season * 6 + number) % 4], "van": VAN[season], "income": [10 ** 6] + [0] * 6, "par": 0,
            "starred": starred(season, number), "lots": lots, "families": families}


def money(week, result, season):
    cost, plan = result
    spend = model.allocate(week, plan)["spend"]
    total = cost + max(2 if season < 5 else 1, int(round(cost * SLACK[season])))
    splits = {0: (1,), 1: (1, 4), 2: (1, 4), 3: (1, 3, 5), 4: (1, 4), 5: (1, 3, 5)}[season]
    income = [0] * 7
    share = [total // len(splits)] * len(splits)
    share[0] += total - sum(share)
    for day, amount in zip(splits, share):
        income[day - 1] = amount
    # Move money earlier until the cheapest plan can be paid as it goes.
    for day in range(1, 8):
        need = sum(spend[:day])
        have = sum(income[:day])
        later = [d for d in range(day, 7) if income[d]]
        while need > have and later:
            d = later.pop(0)
            move = min(income[d], need - have)
            income[d] -= move
            income[0] += move
            have += move
    return income


def houses_for(season, number):
    """Take households in turn so everyone comes round often."""
    pool = SEASON_HOUSES[season]
    start = (number * FAMILY_COUNT[season] + season * 3) % len(pool)
    turned = pool[start:] + pool[:start]
    return list(dict.fromkeys(turned))


def build(season, number):
    houses = houses_for(season, number)
    for attempt in range(600):
        seed = 10007 * (season * 6 + number + 1) + attempt
        week = make(season, number, seed, houses)
        result = planner.solve(week)
        if not result:
            continue
        cost = result[0]
        if not 3 * len(week["families"]) <= cost <= 45:
            continue
        week["par"] = cost
        week["income"] = money(week, result, season)
        again = planner.solve(week)
        if not again or again[0] != cost:
            continue
        if week["starred"]:
            levels = model.judge(week, model.greedy(week))["status"]
            if model.SHORT not in levels.values():
                continue
        # every donated lot must be usable by somebody
        week["plan"] = again[1]
        week["seed"] = seed
        return week
    raise SystemExit("no week for season %d number %d" % (season + 1, number + 1))


def show(week):
    lines = ["    {\"id\": %r, \"season\": %d, \"name\": %r, \"volunteer\": %r, \"van\": %d, \"par\": %d, \"starred\": %r," % (
        week["id"], week["season"], week["name"], week["volunteer"], week["van"], week["par"], week["starred"]),
        "     \"income\": %r," % (week["income"],),
        "     \"lots\": %r," % [tuple(x) for x in week["lots"]],
        "     \"families\": ["]
    for f in week["families"]:
        lines.append("         {\"id\": %r, \"need\": %r, \"wants\": %r, \"days\": %r}," % (f["id"], f["need"], f["wants"], f["days"]))
    lines.append("     ],")
    lines.append("     \"plan\": {")
    for hid, box in week["plan"].items():
        lines.append("         %r: {\"day\": %d, \"items\": %r}," % (hid, box["day"], list(box["items"])))
    lines.append("     }},")
    return "\n".join(lines)


def main():
    for season in range(6):
        weeks = []
        for n in range(6):
            weeks.append(build(season, n))
            w = weeks[-1]
            greedy = model.judge(w, model.greedy(w))
            print(w["id"], "par", w["par"], "money", sum(w["income"]), w["income"], "greedy short", list(greedy["status"].values()).count(0),
                  "seed", w["seed"] % 10007, flush=True)
        text = ('"""Food Bank -- the six weeks of season %d. Made by tools/design.py (do not edit the numbers by hand: change the tool and run it)."""\n\n'
                "WEEKS = (\n%s\n)\n" % (season + 1, "\n".join(show(w) for w in weeks)))
        (GAME / ("weeks_%d.py" % (season + 1))).write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
