"""R4-CA-1: the river maps, a level set of their own. A river runs down one column: the plots beside it grow faster, and
clearing one slows the plots straight downstream of it until it is replanted. These rules apply only while such a map is
being played (runstate.land_map), so every ordinary forest and level grows exactly as before. Starting and leaving a map
is in canopy_handlers_extra; the Activities panel (grove-land.js) lists them."""

import json

import canopy_runstate as runstate
from canopy_helpers import _gb_toast, _log_event, _number_or
from canopy_journal import grove_get, grove_set
from canopy_rules import BARE, GRID_SIZE_PRESETS

RIVER_GROWTH_BONUS = 1.2  # plots beside the river grow 20% faster
RIVER_DRY_FACTOR = 0.9  # ...and 10% slower while a plot upstream of them on the same bank is bare

LAND_SETS = (
    ("river", "River maps",
     "A river runs down one column. Plots beside it grow about 20% faster. It flows downwards: clear a plot on a "
     "bank and the plots below it on that bank grow about 10% slower until it is replanted."),
)
# line: ("col" or "row", number). Goals are per plot, so every map size is judged the same way.
LAND_MAPS = {
    "split_creek": {"set": "river", "title": "Split Creek", "grid": "normal", "line": ("col", 2), "standing": 100},
    "willow_run": {"set": "river", "title": "Willow Run", "grid": "small", "line": ("col", 1), "standing": 140},
    "otter_bend": {"set": "river", "title": "Otter Bend", "grid": "large", "line": ("col", 4), "standing": 110},
}
LAND_BEST_KEY = "land_best"  # browser storage (grove): {map id: fewest seconds}, never in a save

land_run = {"ticks": 0, "done": None}


def land_spec():
    return LAND_MAPS.get(runstate.land_map)


def land_kind():
    spec = land_spec()
    return spec["set"] if spec else None


def line_cells(spec):
    """The plot indices the river (or road) covers on this map's grid."""
    rows, cols = GRID_SIZE_PRESETS[spec["grid"]]
    axis, number = spec["line"]
    return [r * cols + c for r in range(rows) for c in range(cols) if (c if axis == "col" else r) == number]


def land_tile(index):
    """"river" when this tile is the water itself, else None."""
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


def land_tile_note(index):
    """The extra words for a plot's card and screen-reader label ("" off these maps)."""
    if land_kind() == "river" and beside_line(index):
        if dried_out(index):
            return "beside the river, drying out: a plot upstream is bare, so it grows 10% slower until that one is replanted"
        return "beside the river: grows 20% faster"
    return ""


def apply_land_blocks():
    """Lays the river onto the current plots: those tiles are not plots (they never grow and are left out of counts)."""
    spec = land_spec()
    if spec is None:
        return
    for index in line_cells(spec):
        if index < len(runstate.plots):
            plot = runstate.plots[index]
            plot.blocked, plot.state, plot.value, plot.ticks_intact, plot.biodiversity = True, BARE, 0.0, 0, 0.0


def reset_land_run():
    land_run.update(ticks=0, done=None)


def land_goal_parts():
    """[(text, met)] for the map being played."""
    spec = land_spec()
    plots = [p for p in runstate.plots if not p.blocked]
    have = sum(p.value for p in plots)
    need = spec["standing"] * len(plots)
    return [(f"standing value {have:.0f} of {need}", have >= need)]


def land_best():
    raw = grove_get(LAND_BEST_KEY, {})
    if not isinstance(raw, dict):
        return {}
    return {key: int(value) for key, value in raw.items()
            if key in LAND_MAPS and isinstance(value, int) and not isinstance(value, bool) and value >= 0}


def advance_land():
    """The per-tick hook: counts the map's own seconds and records the goal. No limit, nothing is lost."""
    spec = land_spec()
    if spec is None or land_run["done"] is not None:
        return
    land_run["ticks"] += 1
    if not all(met for _text, met in land_goal_parts()):
        return
    land_run["done"] = land_run["ticks"]
    best = land_best()
    if runstate.land_map not in best or land_run["done"] < best[runstate.land_map]:
        best[runstate.land_map] = land_run["done"]
        grove_set(LAND_BEST_KEY, best)
    _log_event("map", f"Map complete: {spec['title']} in {land_run['done']} ticks", None)
    _gb_toast(f"\U0001F5FA️ Map complete: {spec['title']}")


def land_status_text():
    spec = land_spec()
    if spec is None:
        return ""
    head = f"\U0001F30A {spec['title']}"
    if land_run["done"] is not None:
        return f"{head} · ✓ complete in {land_run['done']} ticks. You can keep playing or leave the map."
    parts = [text for text, _met in land_goal_parts()]
    dry = sum(1 for p in runstate.plots if not p.blocked and dried_out(p.index))
    if dry:
        parts.append(f"{dry} riverside plot{'s' if dry != 1 else ''} drying out")
    return f"{head} · " + " · ".join(parts)


def land_maps_json():
    """For the Activities panel: each set with its maps, goals and best times."""
    best = land_best()
    sets = []
    for set_id, title, blurb in LAND_SETS:
        maps = [{
            "id": map_id, "title": spec["title"], "goal": f"Reach {spec['standing']} standing value a plot",
            "size": "{} by {}".format(*GRID_SIZE_PRESETS[spec["grid"]]), "best": best.get(map_id),
            "active": runstate.land_map == map_id,
        } for map_id, spec in LAND_MAPS.items() if spec["set"] == set_id]
        sets.append({"id": set_id, "title": title, "blurb": blurb, "maps": maps,
                     "done": sum(1 for m in maps if m["best"] is not None)})
    return json.dumps({"sets": sets})


def land_state_fields():
    """The save's "land_map" key, only while a map is being played."""
    if land_spec() is None:
        return {}
    return {"land_map": {"id": runstate.land_map, "ticks": land_run["ticks"], "done": land_run["done"]}}


def load_land_state(data):
    """The inverse of land_state_fields(). Call after the plots and grid size are restored."""
    reset_land_run()
    runstate.land_map = None
    saved = data.get("land_map")
    if not isinstance(saved, dict) or not isinstance(saved.get("id"), str):
        return
    spec = LAND_MAPS.get(saved["id"])
    if spec is None or spec["grid"] != runstate.current_grid_size:
        return
    runstate.land_map = saved["id"]
    for index in line_cells(spec):
        runstate.plots[index].blocked = True
    land_run["ticks"] = int(_number_or(saved.get("ticks"), 0, 0, 10 ** 9))
    done = _number_or(saved.get("done"), None, 0, 10 ** 9)
    land_run["done"] = None if done is None else int(done)
