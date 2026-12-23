"""GE-11: the challenge gauntlet, as fixed tables and a solver (no state, no browser calls).

A gauntlet is a hand-built schedule with a fixed severity for every event, so it is the same for everyone and has nothing to
do with the hash-severity pattern of ordinary runs. Each has a par score. Par is PROVED, not guessed: `best_line()` below is an
exact search (the same rules as the engine, tried over every purchase before every event) and `tests/test_gauntlet.py` checks
each table entry against it and replays the best line through the real engine."""

from aftermath_rules import (
    EVENT_BASE_DAMAGE, EVENT_LABEL, GROWTH_COST, GROWTH_INCOME_PER_UNIT, MAX_MITIGATION, RESILIENCE_COST,
    RESILIENCE_MITIGATION_PER_UNIT, STARTING_RESOURCES,
)

# Af4 (owner question, recommended answer applied): a gauntlet run ignores the skill tree (and societal memory, and the other
# run options), so its par is one fixed, provable number for everyone. The run is built "normalised", like a friend's challenge:
# no knowledge is earned and your history is left alone. The par table below was proved with the tree off; do not flip this
# without proving the pars again.
GAUNTLET_TREE_OFF = True
GAUNTLET_PAR_SHARE = 0.9  # par is this share of the best score any line can reach, rounded down (so par is always reachable)

# "optimum" is the best score any line reaches and "par" the share of it above (both are checked against `best_line` by the tests,
# so a change to the rules that moves them fails loudly instead of leaving a wrong number on the page).
GAUNTLETS = {
    "three_floods": {
        "label": "The Three Floods",
        "blurb": "Water three times, with heat, a broken supply line, a storm and some unrest in between.",
        "events": ["flood", "heatwave", "flood", "supply_chain", "flood", "storm", "civil_unrest"],
        "severities": [1.15, 0.95, 1.2, 1.0, 1.25, 1.1, 0.9],
        "optimum": 412.95, "par": 371,
    },
    "blackout_week": {
        "label": "Blackout Week",
        "blurb": "The grid fails four times in seven events, and everything else leans on it.",
        "events": ["infrastructure_failure", "heatwave", "infrastructure_failure", "supply_chain", "infrastructure_failure", "storm", "infrastructure_failure"],
        "severities": [1.2, 1.1, 1.25, 0.9, 1.2, 1.0, 1.1],
        "optimum": 408.0, "par": 367,
    },
    "everyone_is_angry": {
        "label": "Everyone Is Angry",
        "blurb": "Unrest keeps coming back, with shortages and a failing grid feeding it.",
        "events": ["civil_unrest", "supply_chain", "civil_unrest", "heatwave", "civil_unrest", "infrastructure_failure", "civil_unrest"],
        "severities": [1.1, 1.2, 1.15, 0.9, 1.25, 1.05, 1.2],
        "optimum": 490.2, "par": 441,
    },
    "long_hot_summer": {
        "label": "Long Hot Summer",
        "blurb": "Heat after heat, two heat-health emergencies, and the supply and power strain that follows.",
        "events": ["heatwave", "heat_mortality", "heatwave", "heat_mortality", "supply_chain", "heatwave", "infrastructure_failure"],
        "severities": [1.05, 1.2, 1.15, 1.25, 0.95, 1.2, 1.1],
        "optimum": 446.5, "par": 401,
    },
}
GAUNTLET_ORDER = tuple(GAUNTLETS)


def clean_gauntlet_key(value):
    return value if isinstance(value, str) and value in GAUNTLETS else None


def best_line(events, severities, start=STARTING_RESOURCES):
    """(best final resources, line): the highest score ANY allocation can reach on this schedule, and one line that reaches it
    (a list of (resilience units, growth units) to buy before each event). Exact: every affordable purchase before every event
    is tried, keeping for each (resilience, growth) pair only the line with the most resources, which loses nothing because
    more resources with the same buildings is never worse. Same arithmetic as the engine (growth pays at the event, damage is
    base x severity x (1 - mitigation), resources never go below 0). Resilience beyond the 85% cap is never bought (it adds
    nothing)."""
    cap_units = int(-(-round(MAX_MITIGATION / RESILIENCE_MITIGATION_PER_UNIT, 9) // 1))
    states = {(0, 0): (float(start), [])}
    for event_type, severity in zip(events, severities):
        nxt = {}
        for (res_units, growth_units), (resources, line) in states.items():
            for r in range(0, min(cap_units - res_units, int(resources // RESILIENCE_COST)) + 1):
                left = resources - r * RESILIENCE_COST
                for g in range(0, int(left // GROWTH_COST) + 1):
                    rc, gc = res_units + r, growth_units + g
                    after = left - g * GROWTH_COST + int(gc * GROWTH_INCOME_PER_UNIT)
                    mitigation = min(MAX_MITIGATION, rc * RESILIENCE_MITIGATION_PER_UNIT)
                    after = max(0.0, after - EVENT_BASE_DAMAGE[event_type] * severity * (1 - mitigation))
                    held = nxt.get((rc, gc))
                    if held is None or after > held[0] + 1e-12:
                        nxt[(rc, gc)] = (after, line + [(r, g)])
        states = nxt
    return max(states.values(), key=lambda item: item[0])


def par_for(optimum):
    """Par: GAUNTLET_PAR_SHARE of the best reachable score, rounded down."""
    return int(optimum * GAUNTLET_PAR_SHARE)


def par_line_text(line):
    """'Before event 1 buy 3 resilience and 1 growth; ...' for a best line (units bought before each event; none = skip)."""
    parts = []
    for number, (r, g) in enumerate(line, 1):
        bits = ([f"{r} resilience"] if r else []) + ([f"{g} growth"] if g else [])
        parts.append(f"event {number}: " + (" and ".join(bits) if bits else "buy nothing"))
    return "; ".join(parts) + "."


def gauntlet_schedule_text(key):
    """'Flood 1.15x, Heatwave 0.95x, ...' so the whole gauntlet can be read before it starts."""
    spec = GAUNTLETS[key]
    return ", ".join(f"{EVENT_LABEL[e]} {s:.2f}×" for e, s in zip(spec["events"], spec["severities"]))
