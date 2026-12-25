"""Continuum -- R4-PO-1: the lantern keeper (no DOM).

A walk through the city at street level: take supplies at the storehouse, carry them to the residents who need them, and
each delivery lifts a stat. The streets are a small grid; every season brings three new residents, so there is always
a next round and no way to farm one. Nothing here is timed. The saved part is small: `campaign.ui["lantern"]`
= {"season": the season the deliveries belong to, "done": [resident numbers], "visits": deliveries ever}."""

from collections import deque

import sim

KEY = "lantern"
SIZE = 10
PER_SEASON = 3
STORE = (0, 0)
VISITS_MAX = 1_000_000
STEPS = ((0, -1), (1, 0), (0, 1), (-1, 0))  # north, east, south, west
FACING = ("north", "east", "south", "west")

# supply id: (label, what it costs the city, what it lifts, words for the lift)
SUPPLIES = {
    "bread": ("Bread", {"food": 3.0}, {"knowledge": 3.0}, "and tells you something worth knowing (+3 knowledge)"),
    "timber": ("Timber", {"materials": 4.0}, {"tools": 0.5}, "and mends your tools while the wood dries (+0.5 tools)"),
    "seedlings": ("Seedlings", {"materials": 2.0, "food": 1.0}, {"land": 0.01},
                  "and plants them along the lane (land health +1%)"),
}
ASKS = {"bread": "could use some bread", "timber": "needs timber for a repair", "seedlings": "wants seedlings for the lane"}
NAMES = ("Ama", "Bo", "Cato", "Delia", "Emrys", "Fen", "Gita", "Hollis", "Ines", "Juno", "Kip", "Lumi", "Mo", "Nara",
         "Oren", "Pia", "Quim", "Rue", "Sefa", "Tove")


def is_wall(x, y):
    """Outside the town, or inside one of the 2x2 blocks between the streets."""
    if not (0 <= x < SIZE and 0 <= y < SIZE):
        return True
    return x % 3 != 0 and y % 3 != 0


def walls():
    return [[1 if is_wall(x, y) else 0 for x in range(SIZE)] for y in range(SIZE)]


def residents(season, era):
    """This season's three residents: the same every time for one season and era."""
    spots = [(x, y) for y in range(SIZE) for x in range(SIZE)
             if not is_wall(x, y) and x + y >= 6 and (x % 3 != 0 or y % 3 != 0)]
    seed = int(season) * 7919 + sim.era_index(era) * 104729
    out, taken = [], set()
    for number in range(PER_SEASON):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        spot = spots[(seed >> 8) % len(spots)]
        while spot in taken:
            spot = spots[(spots.index(spot) + 7) % len(spots)]
        taken.add(spot)
        need = list(SUPPLIES)[(number + seed // 97) % len(SUPPLIES)]
        out.append({"x": spot[0], "y": spot[1], "need": need, "name": NAMES[(seed >> 16) % len(NAMES)]})
    return out


def record(ui, season):
    """The validated record for this season (an old season's deliveries do not carry over)."""
    raw = ui.get(KEY)
    raw = raw if isinstance(raw, dict) else {}
    visits = raw.get("visits")
    visits = visits if type(visits) is int and 0 <= visits <= VISITS_MAX else 0
    done = raw.get("done") if raw.get("season") == season else []
    done = sorted({n for n in done if type(n) is int and 0 <= n < PER_SEASON}) if isinstance(done, list) else []
    return {"season": season, "done": done, "visits": visits}


def can_afford(state, supply):
    return all(state.resources[key] >= amount for key, amount in SUPPLIES[supply][1].items())


def deliver(ui, state, number, supply):
    """Hands `supply` to resident `number` if it is what they need. Returns a line, or None when refused."""
    entry = record(ui, state.season)
    people = residents(state.season, state.era)
    if not 0 <= number < len(people) or number in entry["done"] or people[number]["need"] != supply:
        return None
    if not can_afford(state, supply):
        return None
    _label, cost, lift, words = SUPPLIES[supply]
    for key, amount in cost.items():
        state.resources[key] -= amount
    for key, amount in lift.items():
        if key == "land":
            state.land_health = min(1.0, state.land_health + amount)
        else:
            state.resources[key] += amount
    entry["done"] = sorted(entry["done"] + [number])
    entry["visits"] = min(VISITS_MAX, entry["visits"] + 1)
    ui[KEY] = entry
    return f"{people[number]['name']} thanks you, {words}."


def ahead(x, y, facing):
    """How many open steps lie straight ahead."""
    dx, dy = STEPS[facing]
    count = 0
    while not is_wall(x + dx * (count + 1), y + dy * (count + 1)):
        count += 1
    return count


def path(start, goal):
    """The shortest walk from start to goal along the streets, as a list of cells after start."""
    came = {start: None}
    queue = deque([start])
    while queue:
        cell = queue.popleft()
        if cell == goal:
            route = []
            while cell != start:
                route.append(cell)
                cell = came[cell]
            return route[::-1]
        for dx, dy in STEPS:
            step = (cell[0] + dx, cell[1] + dy)
            if step not in came and not is_wall(*step):
                came[step] = cell
                queue.append(step)
    return []
