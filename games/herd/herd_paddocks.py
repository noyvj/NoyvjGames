"""Ranch expansion map (GF-9): a small grid of plots where you place paddocks, sheds, capture pipes and biofilters.
Neighbouring plots share bonuses: a capture pipe beside a paddock links it to the biogas line (less methane from the
animals housed there), a biofilter beside a poultry shed cleans the shed's air. Nothing here changes what the coupling
ratio means: the map only housing-bonuses income and trims the methane a round adds. An empty map changes nothing.
Part of the split of the old single-file game.py: see "File map" in games/herd/CLAUDE.md.
"""

from herd_rules import HERD_INCOME_PER_UNIT, POULTRY_INCOME_PER_UNIT

MAP_ROWS = 3
MAP_COLS = 4
PLOT_KINDS = {
    "paddock": {"label": "Paddock", "glyph": "\U0001F33E", "cost": 12, "text": "Houses 6 herd units, +5% income on each housed unit."},
    "shed": {"label": "Poultry shed", "glyph": "\U0001F3E0", "cost": 12, "text": "Houses 8 birds, +5% income on each housed bird."},
    "pipe": {"label": "Capture pipe", "glyph": "\U0001F6B0", "cost": 15, "text": "Links each neighbouring paddock: 15% less methane from its animals."},
    "filter": {"label": "Biofilter", "glyph": "\U0001F4A8", "cost": 15, "text": "Cleans each neighbouring shed: 30% less methane from its birds."},
}
PLOT_ORDER = ["paddock", "shed", "pipe", "filter"]
PADDOCK_CAPACITY = 6
SHED_CAPACITY = 8
HOUSING_BONUS = 0.05
PIPE_METHANE_CUT = 0.15
FILTER_METHANE_CUT = 0.30


def plot_key(row, col):
    return f"{row},{col}"


def in_grid(row, col):
    return 0 <= row < MAP_ROWS and 0 <= col < MAP_COLS


def neighbours(row, col):
    return [(r, c) for r, c in ((row - 1, col), (row + 1, col), (row, col - 1), (row, col + 1)) if in_grid(r, c)]


def kind_at(farm, row, col):
    return farm.map_plots.get(plot_key(row, col))


def _cells(farm, kind):
    return [(r, c) for r in range(MAP_ROWS) for c in range(MAP_COLS) if kind_at(farm, r, c) == kind]


def _has_neighbour(farm, row, col, kind):
    return any(kind_at(farm, r, c) == kind for r, c in neighbours(row, col))


def housed_by_plot(farm, kind):
    """[(cell, animals housed there)]: animals fill the plots of that kind in grid order; the rest live outdoors as before."""
    capacity = PADDOCK_CAPACITY if kind == "paddock" else SHED_CAPACITY
    left = farm.herd_size if kind == "paddock" else farm.poultry_size
    rows = []
    for cell in _cells(farm, kind):
        here = min(capacity, left)
        left -= here
        rows.append((cell, here))
    return rows


def housed_units(farm):
    """(herd units housed, birds housed)."""
    return sum(n for _c, n in housed_by_plot(farm, "paddock")), sum(n for _c, n in housed_by_plot(farm, "shed"))


def linked_paddocks(farm):
    return [cell for cell in _cells(farm, "paddock") if _has_neighbour(farm, cell[0], cell[1], "pipe")]


def cleaned_sheds(farm):
    return [cell for cell in _cells(farm, "shed") if _has_neighbour(farm, cell[0], cell[1], "filter")]


def map_income_bonus(farm):
    """Funds a round the housing earns on top of the normal income (0 for an empty map)."""
    if not farm.map_plots:
        return 0.0
    herd, birds = housed_units(farm)
    return HOUSING_BONUS * (herd * HERD_INCOME_PER_UNIT + birds * POULTRY_INCOME_PER_UNIT)


def map_methane_cut(farm):
    """Methane a round the links remove (0 for an empty map)."""
    if not farm.map_plots:
        return 0.0
    linked = sum(n for cell, n in housed_by_plot(farm, "paddock") if cell in linked_paddocks(farm))
    cleaned = sum(n for cell, n in housed_by_plot(farm, "shed") if cell in cleaned_sheds(farm))
    return PIPE_METHANE_CUT * linked * farm.coupling_ratio() + FILTER_METHANE_CUT * cleaned * farm.poultry_coupling_ratio()


def place_plot(farm, row, col, kind):
    """Builds a plot on an empty cell for its cost. True when built."""
    if kind not in PLOT_KINDS or not in_grid(row, col) or kind_at(farm, row, col) is not None:
        return False
    cost = PLOT_KINDS[kind]["cost"]
    if farm.funds < cost:
        return False
    farm.funds -= cost
    farm.map_plots[plot_key(row, col)] = kind
    return True


def clear_plot(farm, row, col):
    """Removes a plot and gives its whole cost back, so rearranging is always free. True when something was removed."""
    kind = kind_at(farm, row, col) if in_grid(row, col) else None
    if kind is None:
        return False
    del farm.map_plots[plot_key(row, col)]
    farm.funds += PLOT_KINDS[kind]["cost"]
    return True


def clean_plots(raw):
    plots = {}
    if isinstance(raw, dict):
        for key, kind in raw.items():
            if isinstance(key, str) and isinstance(kind, str) and kind in PLOT_KINDS:
                parts = key.split(",")
                if len(parts) == 2 and all(p.isdigit() for p in parts) and in_grid(int(parts[0]), int(parts[1])):
                    plots[plot_key(int(parts[0]), int(parts[1]))] = kind
    return plots
