"""R4-HEPC: snapshots for the Desktop page's extra views (the paddocks on the farm, the gauge cards, the unchecked
farm, the three-round planner). Only desk_commit() changes the farm; everything else just reads it.
Part of the split of the old single-file game.py: see "File map" in games/herd/CLAUDE.md.
"""

import json

import herd_runstate as runstate
from herd_rules import (
    DECOUPLING_MEASURES, GENETICS_RATIO_REDUCTION, LEVER_LABELS, METHANE_PENALTY_WEIGHT, PLANT_BASED_EMISSIONS_MULTIPLIER,
    MAX_PRESSURE, PLANT_PIVOT_COST, PLANT_PIVOT_FRACTION_PER_UNIT,
)
from herd_model import clone_farm, pressure_scale
from herd_buyundo import tracked
from herd_achievements import _check_new_achievements_for_toast
from herd_blind import blind_hidden
from herd_purchases import _buy_bar_changed, purchase_needs_confirm
from herd_planner import PLAN_LEVERS, _plan_buy, project_plan
from herd_renderer import render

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


# --- HEPC-2: the last five rounds of one gauge and what moved it most ---------------------------------------------
GAUGES = {"funds": "Funds", "herd": "Herd", "methane": "Methane", "coupling": "Coupling", "pressure": "Pressure",
          "score": "Score"}
COUPLING_LEVERS = {
    **{key: spec["ratio_reduction"] for key, spec in DECOUPLING_MEASURES.items()},
    "pivot": PLANT_PIVOT_FRACTION_PER_UNIT * (1 - PLANT_BASED_EMISSIONS_MULTIPLIER),
    "genetics": GENETICS_RATIO_REDUCTION,
}


def desk_rounds():
    """One dict per round that has figures, oldest first; the last one is the farm as it is now. A round an older
    save never recorded is left out."""
    farm = runstate.farm
    rows = []
    for index, record in enumerate(farm.round_records[:-1]):
        funds = farm.funds_history[index] if index < len(farm.funds_history) else None
        if record is None or funds is None or index >= len(farm.methane_history):
            continue
        methane = farm.methane_history[index]
        rows.append({
            "round": farm.round_number - (len(farm.round_records) - 1 - index), "herd": record[0],
            "coupling": record[1], "pressure": record[2], "funds": funds, "methane": methane,
            "score": funds - methane * METHANE_PENALTY_WEIGHT,
        })
    rows.append({
        "round": farm.round_number, "herd": farm.herd_size, "coupling": farm.coupling_ratio(),
        "pressure": farm.pressure_fraction(), "funds": farm.funds, "methane": farm.methane, "score": farm.score(),
    })
    return rows


def _gauge_text(key, value):
    if key == "herd":
        return f"{value}"
    if key == "coupling":
        return f"{value:.2f} methane per animal"
    if key == "pressure":
        return f"{value * 100:.0f}% of income lost"
    return f"{value:,.0f}"


def _moved_most(key, rows, bought):
    first, last = rows[0], rows[-1]
    spent = {}
    counts = {}
    for _round, lever, cost in bought:
        spent[lever] = spent.get(lever, 0) + cost
        counts[lever] = counts.get(lever, 0) + 1
    if key == "herd":
        if counts.get("herd"):
            return f"Grow Herd: {counts['herd']} bought."
        return "No animals were bought." if last["herd"] == first["herd"] else "The herd changed through a farm event."
    if key == "coupling":
        effects = {lever: COUPLING_LEVERS[lever] * n for lever, n in counts.items() if lever in COUPLING_LEVERS}
        if effects:
            lever = max(effects, key=effects.get)
            return f"{LEVER_LABELS[lever]}: {counts[lever]} bought."
        if abs(last["coupling"] - first["coupling"]) > 1e-9:
            return "Something bought earlier took effect (a breeding line matured, or a daily perk)."
        return "Nothing bought in these rounds changes it."
    if key in ("methane", "pressure"):
        herd_effect = (last["herd"] - first["herd"]) * first["coupling"]
        ratio_effect = last["herd"] * (last["coupling"] - first["coupling"])
        lead = f"Total methane went up {last['methane'] - first['methane']:,.0f}, and pressure follows the total. " \
            if key == "pressure" else ""
        if abs(herd_effect) < 1e-9 and abs(ratio_effect) < 1e-9:
            return lead + (f"Each round adds about the same: {last['herd']} animals at {last['coupling']:.2f}."
                           if last["herd"] else "There are no animals yet.")
        if abs(herd_effect) >= abs(ratio_effect):
            return lead + f"The herd size: it moves each round's methane by {herd_effect:+.1f}."
        return lead + f"Methane per animal: it moves each round's methane by {ratio_effect:+.1f}."
    if key == "funds":
        total = sum(spent.values())
        earned = last["funds"] - first["funds"] + total
        if total > earned and spent:
            return f"Spending: {total:,.0f} spent, most of it on {LEVER_LABELS[max(spent, key=spent.get)]}."
        return f"Income: about {earned:,.0f} came in, {total:,.0f} was spent."
    money = last["funds"] - first["funds"]
    smoke = -(last["methane"] - first["methane"]) * METHANE_PENALTY_WEIGHT
    if abs(money) >= abs(smoke):
        return f"Funds: they changed the score by {money:+,.0f} (methane by {smoke:+,.0f})."
    return f"Methane: it changed the score by {smoke:+,.0f} (funds by {money:+,.0f})."


def desk_gauge(key):
    """The card for one gauge: its value in each of the last five rounds and what moved it most."""
    if key not in GAUGES:
        return None
    rows = desk_rounds()[-5:]
    bought = [entry for entry in runstate.farm.lever_log if entry[0] >= rows[0]["round"]]
    lines = [f"Round {row['round']}{' (now)' if row is rows[-1] else ''}: {_gauge_text(key, row[key])}" for row in rows]
    why = _moved_most(key, rows, bought) if len(rows) > 1 else "Advance a round to see what moves it."
    return json.dumps({"title": f"{GAUGES[key]}, last {len(rows)} round{'s' if len(rows) != 1 else ''}", "lines": lines,
                       "why": "Moved it most: " + why if len(rows) > 1 else why})


# --- HEPC-5: the unchecked-growth farm, round by round ------------------------------------------------------------
def desk_baseline():
    """Your farm and the "grow unchecked" farm (same herd, nothing spent on cutting methane) for every round both
    have figures for. Nothing is given away during a blind run."""
    if blind_hidden():
        return json.dumps({"hidden": True, "rows": []})
    farm = runstate.farm
    rows = []
    for index, record in enumerate(farm.round_records):
        now = index == len(farm.round_records) - 1
        base = [farm.counterfactual_funds, farm.counterfactual_methane] if now else (
            farm.baseline_records[index] if index < len(farm.baseline_records) else None)
        funds = farm.funds if now else (farm.funds_history[index] if index < len(farm.funds_history) else None)
        if base is None or record is None or funds is None:
            continue
        rows.append({
            "round": farm.round_number - (len(farm.round_records) - 1 - index),
            "herd": farm.herd_size if now else record[0],
            "funds": base[0], "methane": base[1], "pressure": min(MAX_PRESSURE, base[1] / pressure_scale()),
            "yourFunds": funds, "yourMethane": farm.methane if now else farm.methane_history[index],
        })
    return json.dumps({"hidden": False, "rows": rows})


# --- HEPC-7: plan three rounds, see the methane line, then commit this round ---------------------------------------
PLAN_ROUNDS = 3
PLAN_MOST = 20  # of one lever in one round


def _plan_steps(columns_json):
    """[[offset, lever, count], ...] from the page's three columns ({lever: count}); anything else is ignored."""
    try:
        columns = json.loads(columns_json)
    except (TypeError, ValueError):
        return []
    steps = []
    for offset, column in enumerate(columns[:PLAN_ROUNDS] if isinstance(columns, list) else []):
        if not isinstance(column, dict):
            continue
        for key in PLAN_LEVERS:
            count = column.get(key)
            if isinstance(count, int) and not isinstance(count, bool) and count > 0:
                steps.append([offset, key, min(PLAN_MOST, count)])
    return steps


def desk_plan(columns_json):
    """Total methane now and after each of the next three rounds, with the plan and with no purchases, plus what the
    first column would cost. A copy of the farm is played; the farm itself is untouched."""
    farm = runstate.farm
    steps = _plan_steps(columns_json)
    result = project_plan(steps, PLAN_ROUNDS)
    twin = clone_farm(farm)
    for offset, key, count in steps:
        if offset == 0:
            for _ in range(count):
                if not _plan_buy(twin, key):
                    break
    return json.dumps({
        "round": farm.round_number,
        "levers": [[key, LEVER_LABELS[key]] for key in PLAN_LEVERS],
        "plan": [farm.methane] + [row["methane"] for row in result["rows"]],
        "idle": [farm.methane] + [row["methane"] for row in result["idle"]],
        "funds": [farm.funds] + [row["funds"] for row in result["rows"]],
        "skipped": result["skipped"], "cost": farm.funds - twin.funds,
    })


def desk_commit(columns_json):
    """Buys the first column (this round's) exactly as the buttons would, one unit at a time. Returns units bought."""
    bought = 0
    for offset, key, count in _plan_steps(columns_json):
        if offset:
            continue

        def buy(key=key, count=count):
            for _ in range(count):
                if not _plan_buy(runstate.farm, key):
                    return

        before = len(runstate.farm.lever_log)
        tracked(buy)
        bought += len(runstate.farm.lever_log) - before
    _buy_bar_changed()
    render()
    _check_new_achievements_for_toast()
    return bought
