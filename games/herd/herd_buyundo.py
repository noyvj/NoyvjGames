"""R4-HEMO-10 (and the cost list behind the R4-HEMO-1 cards): taking back the last lever bought, until the round advances. Only the purchase itself is reversed (the
units, the funds they cost and their history entries), so anything done since stays as it is. Never saved.
Part of the split of the old single-file game.py: see "File map" in games/herd/CLAUDE.md.
"""

import copy

import herd_runstate as runstate
from herd_rules import PLANT_PIVOT_COST

# key in the purchase history -> the words on the undo bar
LEVER_WORDS = {"herd": "Herd", "feed": "Feed Additives", "caps": "Herd Caps", "capture": "Capture Systems", "pivot": "Plant-Based Pivot"}


def _units(farm, key):
    if key == "herd":
        return farm.herd_size
    if key == "pivot":
        return farm.plant_pivot_investment
    return farm.decoupling_investment[key]


def tracked(action):
    """Runs a purchase and remembers it, if it bought one of the levers."""
    farm = runstate.farm
    before = {key: _units(farm, key) for key in LEVER_WORDS}
    action()
    if runstate.farm is not farm or runstate.sandbox_active:
        return
    for key in LEVER_WORDS:
        units = _units(farm, key) - before[key]
        if units > 0:
            entries = [entry for entry in farm.lever_log if entry[1] == key][-units:]
            runstate.buy_undo = {"farm": farm, "round": farm.round_number, "key": key, "units": units, "entries": entries,
                                 "cost": sum(entry[2] for entry in entries)}


def _valid():
    record, farm = runstate.buy_undo, runstate.farm
    if not record or record["farm"] is not farm or record["round"] != farm.round_number or runstate.sandbox_active:
        return None
    left = _units(farm, record["key"]) - record["units"]
    # the mixer needs one feed unit: a blend made this round keeps the feed it was made with
    if left < 0 or (record["key"] == "feed" and left < 1 and farm.mixer_round == farm.round_number):
        return None
    return record


def buy_undo_label():
    """The line for the undo bar, or "" when there is nothing to take back."""
    record = _valid()
    if not record:
        return ""
    count = f" x{record['units']}" if record["units"] > 1 else ""
    return f"Bought {LEVER_WORDS[record['key']]}{count} for {record['cost']:.0f}."


def take_back():
    """Reverses the remembered purchase. Returns True if it did."""
    record = _valid()
    if not record:
        return False
    farm, key, units = runstate.farm, record["key"], record["units"]
    if key == "herd":
        farm.herd_size -= units
    elif key == "pivot":
        farm.plant_pivot_investment -= units
    else:
        farm.decoupling_investment[key] -= units
    farm.funds += record["cost"]
    farm.lever_log = [entry for entry in farm.lever_log if all(entry is not bought for bought in record["entries"])]
    runstate.buy_undo = None
    return True


COSTS_AHEAD = 5


def lever_costs_line(key):
    """R4-HEMO-1: what the next few units of a lever will cost, one after another, at today's prices."""
    farm = runstate.farm
    if key == "herd":
        scratch = copy.copy(farm)
        costs = []
        for _ in range(COSTS_AHEAD):
            costs.append(scratch.grow_herd_cost())
            scratch.herd_size += 1
    else:
        costs = [PLANT_PIVOT_COST if key == "pivot" else farm.decoupling_cost(key)] * COSTS_AHEAD
    shown = ", ".join(f"{round(cost, 1):g}" for cost in costs)
    have = "unlimited" if runstate.sandbox_active else f"{farm.funds:.0f}"
    return f"Next {COSTS_AHEAD} buys cost {shown}: {round(sum(costs), 1):g} in all. You have {have}."
