"""The check a save's older, core fields pass through before load_state() reads them (the newer fields are cleaned by
their own feature_field functions). A value of the wrong kind is dropped, so it counts as missing: the field keeps its
current value and the load report names it. A hand-edited save must never leave a grid that cannot be drawn or saved.
"""

import math

from grid_rules import PLANT_TYPES

BIG = 10.0 ** 15
MAX_PLANTS = 2000  # far past what funds allow; more would stall the page naming every unit
MAX_EVENTS = 10000

# field -> (lowest allowed, whole number)
NUMBERS = {
    "round_number": (1, True), "demand": (0, False), "funds": (-BIG, False), "emissions": (0, False),
    "bau_emissions": (0, False), "global_reference_emissions": (0, False), "lifetime_revenue": (0, False),
    "lifetime_build_spend": (-BIG, False), "lifetime_maintenance_spend": (0, False),
    "lifetime_disruption_spend": (0, False), "maintenance_actions_count": (0, True),
    "current_clean_streak": (0, True), "best_clean_streak": (0, True),
}
FLAGS = (
    "renewable_unlocked", "info_page_open", "seen_retire_callout", "seen_maintain_callout", "renewable_50_reached",
    "steeper_demand_growth_enabled", "weather_variability_enabled",
)
SERIES = ("clean_fraction_log", "emissions_history", "avg_renewable_cost_history", "global_reference_emissions_history")
PLANT_DICTS = {"plant_counts": True, "cumulative_built": True, "plant_age": False}  # field -> whole numbers


def is_number(value, low=-BIG, high=BIG):
    return (not isinstance(value, bool) and isinstance(value, (int, float)) and low <= value <= high
            and math.isfinite(value))


def is_name(value, names):
    """value in names, for a value that may be a list or a dict (those cannot be looked up)."""
    return isinstance(value, str) and value in names


def is_event(value):
    """A stored disruption: the fields the messages, achievements and run records read."""
    if not isinstance(value, dict) or value.get("type") not in ("brownout", "damage"):
        return False
    if not (is_number(value.get("revenue_loss")) and is_number(value.get("severity"))):
        return False
    if value["type"] == "damage":
        return is_name(value.get("damaged_plant"), PLANT_TYPES)
    return value.get("cause_plant") is None or is_name(value.get("cause_plant"), PLANT_TYPES)


def is_aging_event(value):
    return (isinstance(value, dict) and is_name(value.get("plant"), PLANT_TYPES)
            and is_number(value.get("repair_cost")))


def clean_core_fields(data):
    """A copy of the save with every core field either usable or left out."""
    out = dict(data)
    for key, (low, whole) in NUMBERS.items():
        if key in out:
            if not is_number(out[key], low):
                del out[key]
            elif whole:
                out[key] = int(out[key])
    for key in FLAGS:
        if key in out and not isinstance(out[key], bool):
            del out[key]
    for key in SERIES:
        if key in out:
            if isinstance(out[key], list):
                out[key] = [value for value in out[key] if is_number(value)]
            else:
                del out[key]
    for key, whole in PLANT_DICTS.items():
        if key in out:
            saved = out[key] if isinstance(out[key], dict) else {}
            limit = MAX_PLANTS if key == "plant_counts" else BIG
            out[key] = {
                plant: int(value) if whole else value
                for plant, value in saved.items() if is_number(value, 0, limit)
            }
    if "event_log" in out:
        if isinstance(out["event_log"], list):
            out["event_log"] = [event for event in out["event_log"] if is_event(event)][-MAX_EVENTS:]
        else:
            del out["event_log"]
    for key, check in (("last_event", is_event), ("last_aging_event", is_aging_event)):
        if key in out and out[key] is not None and not check(out[key]):
            del out[key]
    return out
