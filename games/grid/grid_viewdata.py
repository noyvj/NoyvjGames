"""The numbers the page's own scripts draw with (the Desktop tools and the phone layout): one JSON block, written into the
hidden #grid-view-data element on every redraw. Read only: it never changes the grid. The buttons those scripts offer
press the page's ordinary buttons, so every rule, confirmation and announcement stays where it already is.
Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.
"""

import json

from js import document

import grid_runstate as runstate
from grid_rules import (
    DISRUPTION_PROBABILITY_SCALE, EMISSIONS_FACTOR, EMISSIONS_METER_MAX, GENERATION_TYPES,
    MAX_DISRUPTION_PROBABILITY, PLANT_BASE_COST, PLANT_CAPACITY, PLANT_ICON, PLANT_LABEL, PLANT_TYPES,
    REFUND_FRACTION, RENEWABLE_TYPES, WEATHER_VARIANCE_FRACTION,
)
from grid_coach import auto_plan_suggestion

VIEW_HISTORY_MAX = 40


def next_build_cost(plant_type):
    """The price of the unit after the next one, if the next one were built now (the learning curve)."""
    built = runstate.state.cumulative_built
    built[plant_type] += 1
    try:
        return runstate.state.plant_cost(plant_type)
    finally:
        built[plant_type] -= 1


def plant_data(plant_type):
    state = runstate.state
    cost = state.plant_cost(plant_type)
    count = state.plant_counts[plant_type]
    return {
        "type": plant_type,
        "label": PLANT_LABEL[plant_type],
        "icon": PLANT_ICON[plant_type],
        "count": count,
        "cost": cost,
        "base_cost": PLANT_BASE_COST[plant_type],
        "next_cost": next_build_cost(plant_type),
        "output": PLANT_CAPACITY[plant_type],
        "emissions": PLANT_CAPACITY[plant_type] * EMISSIONS_FACTOR[plant_type],
        "storage": plant_type not in GENERATION_TYPES,
        "renewable": plant_type in RENEWABLE_TYPES,
        "affordable": state.funds >= cost,
        "blocked": state.build_block_reason(plant_type) or "",
        "share": state.capacity_share(plant_type) if plant_type in GENERATION_TYPES else 0.0,
        "wear": state.wear_percent(plant_type) if count > 0 else 0,
        "maintain_cost": state.maintenance_cost(plant_type),
        "refund": state._learning_curve_cost(plant_type) * REFUND_FRACTION,
    }


def round_series():
    """One entry per played round that has both a demand and a standing capacity on record (newest last). Saves from
    before the capacity record simply have fewer entries."""
    state = runstate.state
    size = min(len(state.round_snapshots), len(state.capacity_history), VIEW_HISTORY_MAX)
    if not size:
        return []
    rows = []
    for snapshot, supply in zip(state.round_snapshots[-size:], state.capacity_history[-size:]):
        rows.append({
            "round": snapshot["round"], "demand": snapshot["demand"], "supply": supply, "funds": snapshot["funds"],
            "weather_pct": snapshot.get("weather_pct"), "disruption": snapshot.get("disruption"),
            "aging": snapshot.get("aging_plant"),
            "weather": {} if snapshot.get("weather_pct") is None else {
                t: round((factor - 1) * 100) for t, factor in state.renewable_weather_factors(snapshot["round"]).items()
            },
        })
    return rows


def last_run_mix():
    """The plant mix of the newest finished run in the career, as shares of its units' generation capacity; None when
    there is no finished run. A record without "mix" (older) falls back to what it built."""
    history = (runstate.career or {}).get("history") or []
    if not history:
        return None
    record = history[-1]
    counts = record.get("mix") or record.get("built") or {}
    capacity = {t: counts.get(t, 0) * PLANT_CAPACITY[t] for t in GENERATION_TYPES}
    total = sum(capacity.values())
    if total <= 0:
        return None
    return {"shares": {t: capacity[t] / total for t in GENERATION_TYPES}, "built_only": not record.get("mix"),
            "rounds": record.get("rounds", 0)}


def view_data():
    state = runstate.state
    boss = state.boss_spike()
    emissions_history = [float(v) for v in state.emissions_history[-VIEW_HISTORY_MAX:]]
    return {
        "round": state.round_number,
        "funds": state.funds,
        "demand": state.demand + boss,
        "growth": state.demand_growth_this_round(),
        "capacity": state.total_capacity(),
        "renewable_capacity": sum(state.plant_counts[t] * PLANT_CAPACITY[t] for t in RENEWABLE_TYPES),
        "weather_on": state.weather_variability_enabled,
        "weather_swing": WEATHER_VARIANCE_FRACTION,
        "emissions": state.emissions,
        "emissions_max": EMISSIONS_METER_MAX,
        "fossil_share": state.fossil_share(),
        "risk": state.disruption_probability(),
        "score": state.score(),
        "plants": [plant_data(t) for t in PLANT_TYPES],
        "rounds": round_series(),
        "history": {
            "emissions": emissions_history,
            "funds": [float(v) for v in state.funds_history[-VIEW_HISTORY_MAX:]],
            "clean": [float(v) for v in state.clean_fraction_log[-VIEW_HISTORY_MAX:]],
            "risk": [min(MAX_DISRUPTION_PROBABILITY, v / DISRUPTION_PROBABILITY_SCALE) for v in emissions_history],
        },
        "last_run_mix": last_run_mix(),
        "suggestion": auto_plan_suggestion(),
    }


def render_viewdata():
    document.getElementById("grid-view-data").textContent = json.dumps(view_data())
