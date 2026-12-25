"""R4-PG-11 the Moon base scenario (engine): a round is half a lunar day, so odd rounds are sunlit and even rounds are
the long night. Only solar, batteries and a reactor work there. The synodic day is 29.53 Earth days (NASA NSSDCA Moon
Fact Sheet; dated snapshot in data/moon_facts.json, because that page cannot be read from a browser)."""

from grid_rules import PLANT_CAPACITY, SCENARIOS, SCENARIO_ORDER
from grid_state_features import build_blocker, clean_int, feature_field, round_end_hook

MOON_SCENARIO = "moon_base"
LUNAR_SYNODIC_DAYS = 29.53
MOON_PLANT_TYPES = ("solar", "battery", "nuclear")
MOON_COST_MULTIPLIER = {"nuclear": 3.0}
MOON_NO_BUILD_REASON = {
    "coal": "Coal needs air to burn, and the Moon has none.",
    "gas": "Gas needs air to burn, and the Moon has none.",
    "wind": "There is no air on the Moon, so no wind.",
    "hydro": "There is no flowing water on the Moon.",
}
MOON_OTHER_REASON = "Only solar, batteries and a reactor work on the Moon."
SCENARIOS[MOON_SCENARIO] = {
    "label": "Moon base (lunar nights)",
    "funds": 600,
    "plants": {"solar": 4},
    "demand": 30,
    "growth": 3,  # a small colony
}
SCENARIO_ORDER.append(MOON_SCENARIO)


def _clean_moon(raw):
    if not isinstance(raw, dict) or not raw:
        return {}
    nights = clean_int(0, 10 ** 6)(raw.get("nights"))
    return {"nights": nights, "lit": min(nights, clean_int(0, 10 ** 6)(raw.get("lit")))}


feature_field("moon", dict, _clean_moon)


def on_moon(state):
    return state.scenario == MOON_SCENARIO


def is_lunar_night(state, round_number=None):
    number = state.round_number if round_number is None else round_number
    return on_moon(state) and number % 2 == 0


def moon_supply(state, night):
    """Day: reactors plus solar. Night: reactors plus what the batteries stored in the day, at most their capacity and
    at most the solar that charged them."""
    nuclear = state.plant_counts["nuclear"] * PLANT_CAPACITY["nuclear"]
    solar = state.plant_counts["solar"] * PLANT_CAPACITY["solar"]
    if not night:
        return float(nuclear + solar)
    return float(nuclear + min(state.battery_capacity(), solar))


@build_blocker
def moon_blocker(state, plant_type):
    if not on_moon(state) or plant_type in MOON_PLANT_TYPES:
        return ""
    return MOON_NO_BUILD_REASON.get(plant_type, MOON_OTHER_REASON)


@round_end_hook
def moon_after_round(state, info):
    if not is_lunar_night(state, info["round"]):
        return
    counts = state.moon or {"nights": 0, "lit": 0}
    state.moon = {"nights": counts["nights"] + 1, "lit": counts["lit"] + int(info["capacity"] >= info["demand"])}


def moon_status_text(state):
    """The Moon base line (empty in every other scenario)."""
    if not on_moon(state):
        return ""
    night = is_lunar_night(state)
    counts = state.moon or {"nights": 0, "lit": 0}
    return (f"{'Lunar night' if night else 'Lunar day'}: each round is about {LUNAR_SYNODIC_DAYS / 2:.1f} Earth days "
            f"(the Moon's day is {LUNAR_SYNODIC_DAYS} Earth days, NASA Moon Fact Sheet). Night supply now "
            f"{moon_supply(state, True):.0f} of {state.demand:.0f} needed. Nights fully powered: {counts['lit']} of "
            f"{counts['nights']}.")
