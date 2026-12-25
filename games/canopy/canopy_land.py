"""R4-CA-1 / R4-CA-2: playing a river or road map (their rules are in canopy_landrules): the run's clock and goal, the
best times (browser storage), the list for the Activities panel and the save key. Starting and leaving a map is in
canopy_handlers_extra; grove-land.js draws the list."""

import json

import canopy_runstate as runstate
from canopy_helpers import _gb_toast, _log_event, _number_or
from canopy_journal import grove_get, grove_set
from canopy_landrules import LAND_MAPS, beside_line, dried_out, land_spec, line_cells
from canopy_rules import BARE, GRID_SIZE_PRESETS

LAND_SETS = (
    ("river", "River maps",
     "A river runs down one column. Plots beside it grow about 20% faster. It flows downwards: clear a plot on a "
     "bank and the plots below it on that bank grow about 10% slower until it is replanted."),
    ("road", "Road maps",
     "An access road splits the forest. A plot beside it is cheaper to clear (its soil loses 20% less), but "
     "wildlife builds up 20% slower on both sides. Their goals ask for harvested income as well."),
)

LAND_BEST_KEY = "land_best"  # browser storage (grove): {map id: fewest seconds}, never in a save

land_run = {"ticks": 0, "done": None}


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
    parts = [(f"standing value {have:.0f} of {need}", have >= need)]
    if "income" in spec:
        wanted = spec["income"] * len(plots)
        parts.append((f"income {runstate.total_income:.0f} of {wanted}", runstate.total_income >= wanted))
    return parts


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
    icon = "\U0001F30A" if spec["set"] == "river" else "\U0001F6E3\ufe0f"
    head = f"{icon} {spec['title']}"
    if land_run["done"] is not None:
        return f"{head} · ✓ complete in {land_run['done']} ticks. You can keep playing or leave the map."
    parts = [text for text, _met in land_goal_parts()]
    if spec["set"] == "road":
        side = [p for p in runstate.plots if not p.blocked and beside_line(p.index)]
        parts.append(f"wildlife on {sum(1 for p in side if p.has_wildlife())} of {len(side)} roadside plots")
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
            "id": map_id, "title": spec["title"], "goal": f"Reach {spec['standing']} standing value a plot"
            + (f" and bank {spec['income']} income a plot" if "income" in spec else ""),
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
