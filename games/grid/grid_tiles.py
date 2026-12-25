"""R4-PG-18 rule tiles (engine): the rules of a small city are words you move about. A simple builder spends the
budget on whatever gives the most power per coin; your word tiles change what that is. Twelve puzzles, each built from
its number and checked by trying every placement."""

import random
from itertools import permutations

PLANTS = ("Coal", "Gas", "Wind", "Solar", "Hydro")
SMOKE = {"Coal": 3, "Gas": 1, "Wind": 0, "Solar": 0, "Hydro": 0}
EFFECTS = {
    "double_cost": "costs double",
    "half_cost": "costs half",
    "double_power": "pays double power",
    "banned": "is banned",
}
PUZZLE_COUNT = 12


def tile_count(number):
    return 1 if number <= 3 else 2 if number <= 8 else 3


def build_city(puzzle, placed):
    """Spend the budget: the cheapest power first, among plants with a free site. placed = {plant: effect id}."""
    stats = {}
    for plant, (cost, power, sites) in puzzle["plants"].items():
        effect = placed.get(plant)
        if effect == "banned":
            sites = 0
        cost = cost * 2 if effect == "double_cost" else cost // 2 if effect == "half_cost" else cost
        power = power * 2 if effect == "double_power" else power
        stats[plant] = (cost, power, sites)
    money, built = puzzle["budget"], []
    while True:
        open_ = [p for p, (c, _w, s) in stats.items() if c <= money and built.count(p) < s]
        if not open_:
            break
        best = min(open_, key=lambda p: (stats[p][0] / stats[p][1], PLANTS.index(p)))
        money -= stats[best][0]
        built.append(best)
    return {"built": built, "power": sum(stats[p][1] for p in built), "smoke": sum(SMOKE[p] for p in built),
            "left": money}


def solved(puzzle, result):
    return result["power"] >= puzzle["power"] and result["smoke"] <= puzzle["smoke"]


def placements(puzzle):
    """Every way to put all the tiles on different plants."""
    seen = set()
    for chosen in permutations(PLANTS, len(puzzle["tiles"])):
        placed = dict(zip(chosen, puzzle["tiles"]))
        key = tuple(sorted(placed.items()))
        if key not in seen:
            seen.add(key)
            yield placed


def tile_solutions(puzzle):
    return [p for p in placements(puzzle) if solved(puzzle, build_city(puzzle, p))]


_cache = {}


def make_puzzle(number):
    if number in _cache:
        return _cache[number]
    rng = random.Random(f"grid-tiles-{number}")
    while True:
        puzzle = {
            "plants": {p: (10 * (2 + rng.randrange(7)), 5 * (1 + rng.randrange(8)), 1 + rng.randrange(4)) for p in PLANTS},
            "budget": 100 + 20 * rng.randrange(8),
            "tiles": sorted(rng.choice(tuple(EFFECTS)) for _ in range(tile_count(number))),
        }
        options = list(placements(puzzle))
        aim = build_city(puzzle, options[rng.randrange(len(options))])
        puzzle["power"], puzzle["smoke"] = aim["power"], aim["smoke"]
        won = [p for p in options if solved(puzzle, build_city(puzzle, p))]
        if aim["power"] > 0 and len(won) <= 2 and not solved(puzzle, build_city(puzzle, {})):
            _cache[number] = puzzle
            return puzzle
