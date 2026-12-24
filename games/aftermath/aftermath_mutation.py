"""GE-19: the Mutation of the Day as a fixed table and pure helpers. No state and no browser calls (today's date is read
here, and only to pick a row).

The pick is the UTC date's day number through the table in order, so everyone gets the same one on the same day and it
can be read from the code: nothing is rolled. Each row makes one kind of event worse and growth a little cheaper, tuned
so a plain line of play ends within a few per cent of a normal run."""

from datetime import datetime, timezone

from aftermath_rules import EVENT_LABEL


MUTATIONS = {
    "high_water": {"name": "High Water", "event": "flood", "severity": 1.8, "growth_cost": 18},
    "gale_week": {"name": "Gale Week", "event": "storm", "severity": 1.6, "growth_cost": 19},
    "long_heat": {"name": "The Long Heat", "event": "heatwave", "severity": 1.5, "growth_cost": 19},
    "thin_shelves": {"name": "Thin Shelves", "event": "supply_chain", "severity": 1.8, "growth_cost": 19},
    "old_pipes": {"name": "Old Pipes", "event": "infrastructure_failure", "severity": 2.0, "growth_cost": 19},
    "short_tempers": {"name": "Short Tempers", "event": "civil_unrest", "severity": 2.0, "growth_cost": 19},
}


def today_utc():
    return datetime.now(timezone.utc).date()


def mutation_for_date(day):
    keys = list(MUTATIONS)
    return keys[day.toordinal() % len(keys)]


def clean_mutation(value):
    return value if isinstance(value, str) and value in MUTATIONS else ""


def mutation_text(key):
    """'High Water: every flood hits ×1.8 and a growth unit costs 18'."""
    row = MUTATIONS[key]
    return f"{row['name']}: every {EVENT_LABEL[row['event']].lower()} hits ×{row['severity']:g} and a growth unit costs {row['growth_cost']}"
