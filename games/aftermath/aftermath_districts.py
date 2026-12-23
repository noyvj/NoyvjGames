"""GE-8: settlement districts mode, as fixed tables and pure helpers (no state, no browser calls).

An opt-in way to play a run. The settlement is a 3x3 grid of nine districts. Every resilience and growth unit you own is placed
in one district, and every event hits three named districts (a flood hits the harbor, the market and the riverside), so WHERE you
put units matters. Which districts an event hits is fixed by its type and shown before it comes: nothing is a roll. The classic
rules are untouched: with the mode off, none of this code runs."""

from aftermath_rules import MAX_MITIGATION

DISTRICTS = {
    "harbor": {"label": "Harbor", "icon": "\u2693", "blurb": "Docks and sea walls."},
    "market": {"label": "Market", "icon": "\U0001F6D2", "blurb": "Shops and stalls, where crowds gather."},
    "hill": {"label": "Hill", "icon": "\u26F0\ufe0f", "blurb": "High ground, rarely touched."},
    "riverside": {"label": "Riverside", "icon": "\U0001F30A", "blurb": "Homes along the water."},
    "old_town": {"label": "Old Town", "icon": "\U0001F3DB\ufe0f", "blurb": "Dense old streets and wiring."},
    "farmland": {"label": "Farmland", "icon": "\U0001F33E", "blurb": "Fields beyond the walls."},
    "depot": {"label": "Depot", "icon": "\U0001F69B", "blurb": "Warehouses and the grid junction."},
    "campus": {"label": "Campus", "icon": "\U0001F3EB", "blurb": "Schools and meeting halls."},
    "clinic": {"label": "Clinic", "icon": "\U0001F3E5", "blurb": "Care and cool rooms."},
}
DISTRICT_ORDER = tuple(DISTRICTS)  # reading order of the 3x3 grid: row by row
GRID_SIZE = 3
DEFAULT_DISTRICT = "old_town"  # where the selection starts (the middle of the grid)
# The order the units a run starts with (skills, twists) are laid out in, one district at a time, so the start is readable.
AUTO_ORDER = ("old_town", "market", "harbor", "hill", "riverside", "farmland", "depot", "campus", "clinic")

# The three districts each kind of event hits (the damage is shared equally between them).
DISTRICT_HITS = {
    "flood": ("harbor", "market", "riverside"),
    "heatwave": ("market", "old_town", "farmland"),
    "storm": ("harbor", "hill", "depot"),
    "supply_chain": ("harbor", "market", "depot"),
    "infrastructure_failure": ("old_town", "depot", "campus"),
    "civil_unrest": ("market", "old_town", "campus"),
    "heat_mortality": ("riverside", "old_town", "clinic"),
}
# A resilience unit shields its own district by this much against an event that hits it. Because an event hits three of nine
# districts and shares its damage between them, a unit in a hit district is worth 0.30 / 3 = 0.10 of the whole event (twice the
# classic 0.05) and nothing against events that miss it. A district stops improving at the usual 85% cap.
DISTRICT_MITIGATION_PER_UNIT = 0.30
# Growth units in a district that an event hits pay this share of their income for that event (disrupted, not lost).
DISTRICT_DISRUPTED_INCOME_SHARE = 0.5


def blank_layout():
    return {"res": {key: 0 for key in DISTRICT_ORDER}, "grow": {key: 0 for key in DISTRICT_ORDER}}


def auto_layout(resilience_units, growth_units):
    """A fixed starting layout: each kind of unit dealt out one district at a time in AUTO_ORDER."""
    layout = blank_layout()
    for kind, count in (("res", resilience_units), ("grow", growth_units)):
        for number in range(max(0, int(count))):
            layout[kind][AUTO_ORDER[number % len(AUTO_ORDER)]] += 1
    return layout


def layout_to_lists(layout):
    """The saved form: {"res": [9 ints], "grow": [9 ints]} in DISTRICT_ORDER."""
    return {kind: [layout[kind][key] for key in DISTRICT_ORDER] for kind in ("res", "grow")}


def clean_layout(value, resilience_capacity, growth_capacity):
    """A saved layout checked field by field, or None (nine whole numbers of each kind, none negative, never more units
    placed than the run owns)."""
    if not isinstance(value, dict):
        return None
    layout = blank_layout()
    for kind, capacity in (("res", resilience_capacity), ("grow", growth_capacity)):
        raw = value.get(kind)
        if not isinstance(raw, list) or len(raw) != len(DISTRICT_ORDER):
            return None
        if any(isinstance(n, bool) or not isinstance(n, int) or n < 0 for n in raw) or sum(raw) > capacity:
            return None
        layout[kind] = dict(zip(DISTRICT_ORDER, raw))
    return layout


def placed(layout, kind):
    return sum(layout[kind].values())


def resilience_part(layout, event_type=None):
    """The mitigation the placed resilience gives: the average over the districts the event hits (all nine for None, the
    figure the Mitigation bar shows)."""
    keys = DISTRICT_HITS.get(event_type, DISTRICT_ORDER)
    return sum(min(MAX_MITIGATION, DISTRICT_MITIGATION_PER_UNIT * layout["res"][key]) for key in keys) / len(keys)


def income_units(layout, event_type=None):
    """Growth units that pay at an event: placed units, those in a hit district at the disrupted share (all at full for None)."""
    hit = DISTRICT_HITS.get(event_type, ())
    return sum(count * (DISTRICT_DISRUPTED_INCOME_SHARE if key in hit else 1.0) for key, count in layout["grow"].items())


def hit_names(event_type):
    return [DISTRICTS[key]["label"] for key in DISTRICT_HITS.get(event_type, ())]


def hit_text(event_type):
    names = hit_names(event_type)
    return "hits " + ", ".join(names) if names else ""


def move_cursor(key, drow, dcol):
    """The district a step on the grid lands on (staying put at an edge)."""
    index = DISTRICT_ORDER.index(key) if key in DISTRICTS else DISTRICT_ORDER.index(DEFAULT_DISTRICT)
    row = min(GRID_SIZE - 1, max(0, index // GRID_SIZE + drow))
    col = min(GRID_SIZE - 1, max(0, index % GRID_SIZE + dcol))
    return DISTRICT_ORDER[row * GRID_SIZE + col]
