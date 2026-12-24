"""The page's read-and-act API for the pointer and touch views: building cards, the tap sheet and menus.

Every function returns plain text or JSON text, so a script can call it through `window.pyodide.globals.get(name)`
without PyProxy bookkeeping. Actions go through the very same handler factories the Work, Build and Research panels
use, so there is one set of rules. While watch mode runs, actions are refused (the copy plays itself)."""

import json

import buildingfacts
import hamlet
import sim

import continuum_runstate as runstate
from continuum_base import current_effects
from continuum_panels import (
    _make_assign_handler, _make_build_handler, _make_research_handler, _make_unassign_handler,
)

WATCHING = "Watch mode is on. Stop watching to act."


def _station(station_id):
    station = hamlet.STATIONS_BY_ID.get(station_id)
    if station is None or sim.era_index(station["era"]) > sim.era_index(runstate.state.era):
        return None
    return station


def inspect_building(station_id):
    """One building's card as JSON ('null' for a building this settlement does not have)."""
    return json.dumps(buildingfacts.card(station_id, runstate.state, runstate.tree, current_effects()))


def inspect_station_list():
    """Every building the settlement has reached, in the Hamlet order, with its current count."""
    rows = []
    effects = current_effects()
    for station in hamlet.stations_for_era(runstate.state.era):
        view = hamlet.station_view(station, runstate.state, effects)
        x, z = hamlet.position(station)
        rows.append({"id": station["id"], "name": station["label"], "emoji": station["emoji"],
                     "shape": station["shape"], "x": x, "z": z, "count": view["count"] or 0,
                     "text": view["count_text"], "ok": view["primary_ok"]})
    return json.dumps(rows)


def inspect_action(station_id, action):
    """'assign', 'unassign' or 'build' at a station. Returns one plain sentence saying what happened."""
    station = _station(station_id)
    if station is None:
        return "That building is not available."
    if runstate.watch_active:
        return WATCHING
    role, building = station["role"], station["building"]
    state = runstate.state
    if action == "assign" and role:
        before = state.allocation[role]
        _make_assign_handler(role)()
        after = runstate.state.allocation[role]
        return f"{station['label']}: {after} working." if after != before else "Nobody is idle."
    if action == "unassign" and role:
        before = state.allocation[role]
        _make_unassign_handler(role)()
        after = runstate.state.allocation[role]
        return f"{station['label']}: {after} working." if after != before else "Nobody is working there."
    if action == "build" and building:
        before = state.buildings[building]
        _make_build_handler(building)()
        label = sim.BUILDING_LABEL[building]
        if runstate.state.buildings[building] != before:
            return f"Built {label}. You now have {runstate.state.buildings[building]}."
        return f"Not enough materials for {label}: it costs {sim.BUILDING_COST[building]:.0f}."
    return "That is not something this building can do."


def inspect_research(station_id):
    """The research that improves a station, as JSON rows (known, available and locked)."""
    if _station(station_id) is None:
        return "[]"
    return json.dumps(buildingfacts.research_rows(runstate.tree, runstate.state.resources, station_id))


def inspect_study(node_id):
    """Study one research node through the research panel's own handler."""
    if node_id not in runstate.tree.nodes:
        return "No such research."
    if runstate.watch_active:
        return WATCHING
    name = runstate.tree.nodes[node_id].name
    if runstate.tree.is_researched(node_id):
        return f"{name} is already known."
    _make_research_handler(node_id)()
    return f"Studied {name}." if runstate.tree.is_researched(node_id) else f"Not enough knowledge for {name}, or it is locked."
