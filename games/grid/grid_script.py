"""R4-PG-27 storm scripts (engine): write IF-THEN rules that keep the lights on through a storm, in as few rules as
you can. Eight storms, each built from its number and its par found by trying every set of rules."""

import random
from itertools import combinations

TICKS = 8
BATTERY_SIZE = 60
BATTERY_OUTPUT = 30
GAS_OUTPUT = 40
MAX_RULES = 4
WIND_OUTPUT = {"calm": 0, "breezy": 30, "gale": 45}
CONDITIONS = {
    "always": ("always", lambda t, charge: True),
    "gale": ("there is a gale", lambda t, charge: t["wind"] == "gale"),
    "calm": ("the air is calm", lambda t, charge: t["wind"] == "calm"),
    "dark": ("it is dark", lambda t, charge: t["sun"] == 0),
    "high": ("demand is high", lambda t, charge: t["demand"] >= 60),
    "low_battery": ("the battery is under half", lambda t, charge: charge < BATTERY_SIZE / 2),
}
ACTIONS_TEXT = {"park": "park the turbines", "gas": "start the gas turbine", "battery": "use the battery"}
RULES = tuple((c, a) for c in CONDITIONS for a in ACTIONS_TEXT)


def rule_text(rule):
    condition, action = rule
    lead = "Always" if condition == "always" else f"If {CONDITIONS[condition][0]},"
    return f"{lead} {ACTIONS_TEXT[action]}"


def run_storm(puzzle, rules):
    """Play the storm. Turbines run unless parked; spare power charges the battery. Returns (survived, log lines)."""
    charge, gas_used, log = puzzle["charge"], 0, []
    for number, tick in enumerate(puzzle["ticks"], 1):
        switches = {action for condition, action in rules if CONDITIONS[condition][1](tick, charge)}
        gale_damage = tick["wind"] == "gale" and "park" not in switches
        wind = 0 if "park" in switches else WIND_OUTPUT[tick["wind"]]
        gas = GAS_OUTPUT if "gas" in switches else 0
        gas_used += 1 if gas else 0
        supply = wind + tick["sun"] + gas
        drawn = min(charge, BATTERY_OUTPUT, max(0, tick["demand"] - supply)) if "battery" in switches else 0
        charge -= drawn
        supply += drawn
        line = f"Hour {number}: {tick['wind']} wind, sun {tick['sun']}, need {tick['demand']}, got {supply}"
        if gale_damage:
            return False, log + [line + ". The turbines ran in a gale and broke."]
        if supply < tick["demand"]:
            return False, log + [line + ". The lights went out."]
        if gas_used > puzzle["gas_hours"]:
            return False, log + [line + ". The gas tank ran dry."]
        charge = min(BATTERY_SIZE, charge + max(0, supply - tick["demand"]))
        log.append(line + f"; battery {charge}.")
    return True, log


def par_rules(puzzle, limit=MAX_RULES):
    """The fewest rules that survive, or None."""
    for count in range(limit + 1):
        for chosen in combinations(RULES, count):
            if run_storm(puzzle, chosen)[0]:
                return count
    return None


STORM_COUNT = 8
_cache = {}


def wanted_par(number):
    return 1 if number <= 2 else 2 if number <= 5 else 3


def make_storm(number):
    if number in _cache:
        return _cache[number]
    rng = random.Random(f"grid-storm-script-{number}")
    while True:
        puzzle = {
            "ticks": [{"wind": rng.choice(("calm", "breezy", "breezy", "gale")), "sun": rng.choice((0, 0, 10, 20, 30)),
                       "demand": 10 * (2 + rng.randrange(6))} for _ in range(TICKS)],
            "charge": 10 * rng.randrange(7),
            "gas_hours": 1 + rng.randrange(5),
        }
        if not run_storm(puzzle, ())[0] and par_rules(puzzle, wanted_par(number)) == wanted_par(number):
            puzzle["par"] = wanted_par(number)
            _cache[number] = puzzle
            return puzzle
