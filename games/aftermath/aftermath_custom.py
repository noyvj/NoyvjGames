"""E-6: custom rules (opt-in sliders for event count, starting resources, damage scale and growth income) as pure helpers.

No state and no browser calls. The knowledge multiplier compares two numbers worked out the same way: the most resources a
plain line (some resilience first, then growth whenever it still pays for itself, no skills) ends with on a standard
Classic run, divided by the same under the player's settings. So a custom run played well pays about what a Classic run
played well pays, however easy or hard the sliders are set, and there is nothing to farm."""

from aftermath_rules import (
    EVENT_BASE_DAMAGE, EVENT_SCHEDULE, GROWTH_COST, GROWTH_INCOME_PER_UNIT, MAX_MITIGATION, RESILIENCE_COST,
    RESILIENCE_MITIGATION_PER_UNIT, STARTING_RESOURCES,
)


# key -> (label, lowest, highest, step, standard value). "events" has no fixed standard: it is the scenario's own length.
CUSTOM_SLIDERS = {
    "events": ("Number of events", 3, 14, 1, None),
    "resources": ("Starting resources", 100, 300, 10, int(STARTING_RESOURCES)),
    "damage": ("Damage scale (percent)", 50, 200, 10, 100),
    "income": ("Growth income per unit", 4, 12, 1, GROWTH_INCOME_PER_UNIT),
}
CUSTOM_MULTIPLIER_MIN = 0.001
CUSTOM_MULTIPLIER_MAX = 3.0
_MOST_RESILIENCE = int(MAX_MITIGATION / RESILIENCE_MITIGATION_PER_UNIT + 1e-9)
_cache = {}


def standard_tuning(default_events):
    """The slider values that change nothing for a scenario `default_events` long."""
    return {key: (default_events if key == "events" else spec[4]) for key, spec in CUSTOM_SLIDERS.items()}


def clean_tuning(value, default_events):
    """A full, in-range settings dict, or None when `value` is not one (or changes nothing)."""
    if not isinstance(value, dict):
        return None
    out = {}
    for key, (_label, low, high, step, _standard) in CUSTOM_SLIDERS.items():
        number = value.get(key)
        if isinstance(number, bool) or not isinstance(number, int):
            return None
        is_scenario_length = key == "events" and number == default_events
        if not is_scenario_length and not (low <= number <= high and (number - low) % step == 0):
            return None
        out[key] = number
    return None if out == standard_tuning(default_events) else out


def cycled(schedule, count):
    """The scenario's schedule repeated or cut to `count` events."""
    return [schedule[i % len(schedule)] for i in range(count)]


def _plain_line(events, resources, damage_scale, income, resilience_first):
    left, resilience, growth = float(resources), 0, 0
    for index, event_type in enumerate(events):
        while resilience < resilience_first and left >= RESILIENCE_COST:
            left -= RESILIENCE_COST
            resilience += 1
        # A unit bought now pays once per event still to come, this one included.
        if income * (len(events) - index) > GROWTH_COST:
            units = int(left // GROWTH_COST)
            left -= units * GROWTH_COST
            growth += units
        left += int(growth * income)
        mitigation = min(MAX_MITIGATION, resilience * RESILIENCE_MITIGATION_PER_UNIT)
        left = max(0.0, left - EVENT_BASE_DAMAGE[event_type] * damage_scale * (1 - mitigation))
    return left


def reference_best(events, resources, damage_scale, income):
    """The most resources any of the plain lines ends with."""
    key = (tuple(events), resources, damage_scale, income)
    if key not in _cache:
        _cache[key] = max(_plain_line(events, resources, damage_scale, income, k) for k in range(_MOST_RESILIENCE + 1))
    return _cache[key]


def knowledge_multiplier(events, tuning):
    """The shown difficulty multiplier for a run of `events` under `tuning` (1.0 with no tuning)."""
    if not tuning:
        return 1.0
    standard = reference_best(EVENT_SCHEDULE, STARTING_RESOURCES, 1.0, GROWTH_INCOME_PER_UNIT)
    mine = reference_best(events, tuning["resources"], tuning["damage"] / 100.0, tuning["income"])
    ratio = standard / max(1.0, mine)
    return round(min(CUSTOM_MULTIPLIER_MAX, max(CUSTOM_MULTIPLIER_MIN, ratio)), 3)


def tuning_text(tuning):
    """The settings in words, for history, summaries and blurbs."""
    return (
        f"{tuning['events']} events, {tuning['resources']} starting resources, {tuning['damage']}% damage, "
        f"growth {tuning['income']} per unit"
    )
