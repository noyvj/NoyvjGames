"""R4-HEPC: read-only snapshots for the Desktop page's extra views (the paddocks on the farm). Nothing here changes
the farm or the save.
Part of the split of the old single-file game.py: see "File map" in games/herd/CLAUDE.md.
"""

import json

import herd_runstate as runstate
from herd_rules import LEVER_LABELS, PLANT_PIVOT_COST
from herd_model import clone_farm
from herd_purchases import purchase_needs_confirm
from herd_planner import _plan_buy

# (lever, the place on the farm it lives, the id of its real button on the page)
PADDOCKS = (
    ("herd", "Barn", "grow-herd-button"),
    ("feed", "Feed trough", "feed-invest-button"),
    ("caps", "Fence", "caps-invest-button"),
    ("capture", "Gas tank", "capture-invest-button"),
    ("pivot", "Plant field", "plant-pivot-invest-button"),
)


def _count(farm, key):
    if key == "herd":
        return farm.herd_size
    if key == "pivot":
        return farm.plant_pivot_investment
    return farm.decoupling_investment[key]


def desk_paddocks():
    """Herd, methane and income now, and for each lever what one press of its button would cost and change."""
    farm = runstate.farm
    levers = []
    for key, place, button in PADDOCKS:
        if key == "pivot":
            units, cost = 1, PLANT_PIVOT_COST
        else:
            units, cost = farm.bulk_plan(key, runstate.bulk_mode)
        twin = clone_farm(farm)
        twin.funds = 1e12
        for _ in range(max(1, units)):
            _plan_buy(twin, key)
        levers.append({
            "key": key, "place": place, "button": button, "label": LEVER_LABELS[key], "count": _count(farm, key),
            "units": units, "cost": cost or (farm.grow_herd_cost() if key == "herd" else farm.decoupling_cost(key) if key != "pivot" else cost),
            # True when the game itself asks before this purchase (so the farm does not ask twice).
            "asks": key == "pivot" or bool(units and purchase_needs_confirm(cost)),
            "methane": twin.methane_this_round(), "income": twin.income_breakdown()["total"],
        })
    return json.dumps({
        "herd": farm.herd_size, "methane": farm.methane_this_round(), "income": farm.income_breakdown()["total"],
        "funds": farm.funds, "levers": levers,
    })
