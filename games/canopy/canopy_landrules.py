"""R4-CA-1 / R4-CA-2: the river and road maps and their effect on a plot. Pure rules on the live grid; they do nothing
unless such a map is being played (runstate.land_map), so every ordinary forest and level grows exactly as before."""

import canopy_runstate as runstate
from canopy_rules import BARE, GRID_SIZE_PRESETS

RIVER_GROWTH_BONUS = 1.2  # plots beside the river grow 20% faster
RIVER_DRY_FACTOR = 0.9  # ...and 10% slower while a plot upstream of them on the same bank is bare
ROAD_SOIL_FACTOR = 0.8  # clearing a plot beside the road costs its soil 20% less
ROAD_WILDLIFE_FACTOR = 0.8  # ...but wildlife builds up 20% slower on both sides of the road

# line: ("col" or "row", number). Goals are per plot, so every map size is judged the same way.
LAND_MAPS = {
    "split_creek": {"set": "river", "title": "Split Creek", "grid": "normal", "line": ("col", 2), "standing": 100},
    "willow_run": {"set": "river", "title": "Willow Run", "grid": "small", "line": ("col", 1), "standing": 140},
    "otter_bend": {"set": "river", "title": "Otter Bend", "grid": "large", "line": ("col", 4), "standing": 110},
    "haul_road": {"set": "road", "title": "Haul Road", "grid": "normal", "line": ("col", 3), "standing": 80, "income": 10},
    "ridge_road": {"set": "road", "title": "Ridge Road", "grid": "normal", "line": ("row", 2), "standing": 90, "income": 15},
    "long_track": {"set": "road", "title": "Long Track", "grid": "large", "line": ("col", 3), "standing": 90, "income": 20},
}


def land_spec():
    return LAND_MAPS.get(runstate.land_map)


def land_kind():
    spec = land_spec()
    return spec["set"] if spec else None


def line_cells(spec):
    """The plot indices the river or road covers on this map's grid."""
    rows, cols = GRID_SIZE_PRESETS[spec["grid"]]
    axis, number = spec["line"]
    return [r * cols + c for r in range(rows) for c in range(cols) if (c if axis == "col" else r) == number]


def land_tile(index):
    """"river" or "road" when this tile is the line itself, else None."""
    spec = land_spec()
    return spec["set"] if spec and index in line_cells(spec) else None


def beside_line(index):
    spec = land_spec()
    if spec is None:
        return False
    row, col = divmod(index, runstate.GRID_COLS)
    axis, number = spec["line"]
    return abs((col if axis == "col" else row) - number) == 1


def dried_out(index):
    """True when a plot beside the river has a bare plot upstream (above it) on the same bank."""
    if land_kind() != "river" or not beside_line(index):
        return False
    cols = runstate.GRID_COLS
    return any(runstate.plots[above].state == BARE and not runstate.plots[above].blocked
               for above in range(index % cols, index, cols))


def land_growth_multiplier(plot):
    """1.0 everywhere except beside a river on a river map."""
    if plot.region != "main" or land_kind() != "river" or not beside_line(plot.index):
        return 1.0
    return RIVER_GROWTH_BONUS * (RIVER_DRY_FACTOR if dried_out(plot.index) else 1.0)


def land_soil_factor(plot):
    """1.0 everywhere except beside a road: the share of the usual soil loss a clear costs there."""
    if plot.region != "main" or land_kind() != "road" or not beside_line(plot.index):
        return 1.0
    return ROAD_SOIL_FACTOR


def land_wildlife_factor(plot):
    """1.0 everywhere except beside a road: how fast wildlife builds up there."""
    if plot.region != "main" or land_kind() != "road" or not beside_line(plot.index):
        return 1.0
    return ROAD_WILDLIFE_FACTOR


def land_tile_note(index):
    """The extra words for a plot's card and screen-reader label ("" off these maps)."""
    if not beside_line(index):
        return ""
    if land_kind() == "road":
        return "beside the road: a clear costs the soil 20% less, and wildlife builds up 20% slower"
    if dried_out(index):
        return "beside the river, drying out: a plot upstream is bare, so it grows 10% slower until that one is replanted"
    return "beside the river: grows 20% faster"
