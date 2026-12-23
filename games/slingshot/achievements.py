"""Slingshot -- achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save).

Everything is computed from facts about the player's progress (the missions reached with the fuel each used, the flights flown and the time-slider
uses), never stored separately, so a loaded save and a played one can never disagree; the saved list is a write-only projection that load never reads
back. All fourteen are reachable by plain play on any difficulty (the level changes only how the suggestion ladder opens and no achievement reads it),
none is hidden, none is timed or luck-based, and every one shows a number so the player can see how close they are. "Thrifty" counts missions finished
with no more fuel than the stored reference plan spends (a plan that matches the reference counts), so the reference plan itself earns it.
Nothing here reads a clock or a random source.
"""

import missions

TOTAL = len(missions.ORDER)
GIANTS = ("io", "europa", "ganymede", "callisto")           # the four big moons of Jupiter
THRIFTY_NEED = 5
FRUGAL_NEED = 20
SCRUB_NEED = 100

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_flight", "First Flight", "Fly a plan.", "flights", 1),
    ("near_neighbour", "Near Neighbour", "Reach the Moon.", "moon", 1),
    ("red_neighbour", "Red Neighbour", "Reach Mars.", "mars", 1),
    ("ten_moons", "Ten Moons", "Finish 10 missions.", "done", 10),
    ("twenty_moons", "Twenty Moons", "Finish 20 missions.", "done", 20),
    ("all_thirty_six", "All Thirty-Six", "Finish all %d missions." % TOTAL, "done", TOTAL),
    ("slingshot", "Slingshot", "Finish a mission that needs a gravity assist.", "assists", 1),
    ("double_assist", "Double Assist", "Finish two missions that need a gravity assist.", "assists", 2),
    ("thrifty", "Thrifty", "Finish %d missions with no more fuel than the Desk's own plan." % THRIFTY_NEED, "thrifty", THRIFTY_NEED),
    ("frugal_fleet", "Frugal Fleet", "Finish %d missions with no more fuel than the Desk's own plan." % FRUGAL_NEED, "thrifty", FRUGAL_NEED),
    ("four_giants", "Four Giants", "Reach all four big moons of Jupiter: Io, Europa, Ganymede and Callisto.", "giants", len(GIANTS)),
    ("ringed_one", "The Ringed One", "Reach Titan, the big moon of Saturn.", "titan", 1),
    ("far_shore", "Far Shore", "Reach Triton, the backwards moon of Neptune.", "triton", 1),
    ("scrubber", "Scrubber", "Move the time slider %d times." % SCRUB_NEED, "scrubs", SCRUB_NEED),
)

IDS = tuple(a[0] for a in ACHIEVEMENTS)


def facts_of(reached, flights, scrubs):
    """The numbers the achievements read: `reached` (mission id -> {fuel, flights}), the flights flown and the time-slider uses."""
    dests = {missions.BY_ID[k]["dest"] for k in reached}
    return {
        "flights": flights, "scrubs": scrubs, "done": len(reached),
        "moon": 1 if "moon" in dests else 0, "mars": 1 if "mars" in dests else 0,
        "titan": 1 if "titan" in dests else 0, "triton": 1 if "triton" in dests else 0,
        "giants": sum(1 for d in GIANTS if d in dests),
        "assists": sum(1 for k in reached if missions.BY_ID[k]["goal"].get("after")),
        "thrifty": sum(1 for k, v in reached.items() if v["fuel"] <= missions.BY_ID[k]["cost"] + 1e-9),
    }


def earned(facts):
    """The ids earned right now, in manifest order."""
    return [i for i, _l, _d, fact, need in ACHIEVEMENTS if facts.get(fact, 0) >= need]


def view(facts):
    out = []
    for i, label, description, fact, need in ACHIEVEMENTS:
        have = min(facts.get(fact, 0), need)
        out.append({"id": i, "label": label, "description": description, "earned": have >= need, "have": have, "need": need})
    return out
