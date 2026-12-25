"""R4-PG-7 two operators (engine): a case is built from a short code, with no server. Seat A sees the supply units; seat
B sees the districts, the demand programmes and the weather. Only together can they cover the evening peak in budget."""

import random

LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ"
SUPPLY_NAMES = ("Ridge wind", "Field solar", "River hydro", "Gas peaker", "Harbour battery", "Old coal unit")
COOP_DISTRICTS = ("Riverside", "Old Town", "Docklands", "Hillview")
PROGRAMMES = ("Off-peak laundry", "Dimmed street lights", "Factory shift swap", "Pre-cooled library")
FORECASTS = (("still", "Ridge wind", "A still evening: Ridge wind gives half."),
             ("cloud", "Field solar", "Heavy cloud: Field solar gives half."),
             ("drought", "River hydro", "The river is low: River hydro gives half."))


def clean_code(text):
    code = "".join(c for c in str(text).upper() if c in LETTERS)
    return code[:5] if len(code) >= 5 else ""


def new_code(rng=random):
    return "".join(LETTERS[rng.randrange(len(LETTERS))] for _ in range(5))


def _draft(rng):
    supply = [{"name": n, "output": 10 + 5 * rng.randrange(7), "cost": 10 + 5 * rng.randrange(9)} for n in SUPPLY_NAMES]
    programmes = [{"name": n, "saving": 5 + 5 * rng.randrange(4), "cost": 5 + 5 * rng.randrange(5)} for n in PROGRAMMES]
    districts = [{"name": n, "demand": 20 + 5 * rng.randrange(8)} for n in COOP_DISTRICTS]
    forecast = FORECASTS[rng.randrange(len(FORECASTS))]
    return {"supply": supply, "programmes": programmes, "districts": districts, "forecast": forecast,
            "budget": 60 + 5 * rng.randrange(20)}


def outcome(case, supply_mask, programme_mask):
    """(shortfall, cost) for one choice of each seat."""
    halved = case["forecast"][1]
    given = sum(u["output"] // 2 if u["name"] == halved else u["output"]
                for i, u in enumerate(case["supply"]) if supply_mask >> i & 1)
    saved = sum(p["saving"] for i, p in enumerate(case["programmes"]) if programme_mask >> i & 1)
    cost = (sum(u["cost"] for i, u in enumerate(case["supply"]) if supply_mask >> i & 1)
            + sum(p["cost"] for i, p in enumerate(case["programmes"]) if programme_mask >> i & 1))
    need = sum(d["demand"] for d in case["districts"]) - saved
    return max(0, need - given), cost


def coop_solutions(case):
    out = []
    for s in range(2 ** len(SUPPLY_NAMES)):
        for p in range(2 ** len(PROGRAMMES)):
            short, cost = outcome(case, s, p)
            if short == 0 and cost <= case["budget"]:
                out.append((s, p))
    return out


def build_case(code):
    """The case for a code: the first draft that can be solved in only a few ways and needs a programme."""
    rng = random.Random("grid-coop-" + code)
    while True:
        case = _draft(rng)
        found = coop_solutions(case)
        if 1 <= len(found) <= 8 and all(p for _s, p in found):
            return case
