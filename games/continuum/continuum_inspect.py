"""The page's read-and-act API for the pointer and touch views: building cards, the tap sheet and menus.

Every function returns plain text or JSON text, so a script can call it through `window.pyodide.globals.get(name)`
without PyProxy bookkeeping. Actions go through the very same handler factories the Work, Build and Research panels
use, so there is one set of rules. While watch mode runs, actions are refused (the copy plays itself)."""

import json

import buildingfacts
import citizens
import hamlet
import heritage
import sim

import continuum_runstate as runstate
from continuum_advance import on_advance_season
from continuum_base import _citizens_on, current_effects
from continuum_founders import settlement_name
from continuum_panels import (
    _make_assign_handler, _make_build_handler, _make_research_handler, _make_unassign_handler,
)
from continuum_savestate import get_state, load_state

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


def inspect_node(node_id):
    """One research node as a one-row JSON list (the same shape as inspect_research), '[]' when unknown."""
    node = runstate.tree.nodes.get(node_id)
    if node is None:
        return "[]"
    return json.dumps([buildingfacts.research_row(runstate.tree, runstate.state.resources, node)])


def palette_index():
    """Everything the command palette can jump to: buildings, research, citizens, heritage sites and eras."""
    state, tree, ui = runstate.state, runstate.tree, runstate.campaign.ui
    items = []

    def add(kind, item_id, name, detail):
        items.append({"kind": kind, "id": item_id, "name": name, "detail": detail})

    for station in hamlet.stations_for_era(state.era):
        add("Building", station["id"], station["label"], sim.ERA_LABEL[station["era"]])
    for node in tree.visible_nodes():
        row = buildingfacts.research_row(tree, state.resources, node)
        add("Research", node.node_id, node.name, f"{row['era']}, {row['status']}")
    if _citizens_on():
        for citizen in citizens.get(ui)["roster"]:
            add("Citizen", citizen["born"], citizen["name"], citizens.stage_of(citizen, state.era)["title"])
    for site in heritage.sites_before(runstate.campaign.furthest_era, ui):
        add("Heritage", site["era"], site["name"], "standing" if site["kept"] else "demolished")
    looking_back = set(runstate.campaign.revisitable_eras())
    for era in sim.ERA_ORDER:
        where = "now" if era == state.era else "look back" if era in looking_back else "not reached yet"
        add("Era", era, f"{sim.ERA_LABEL[era]} era", where)
    return json.dumps(items)


def log_entries_json():
    """The log for the docked panel, newest first: chronicle entries plus the citizen-of-the-season lines.
    Each row's "type" is what the filter chips use: events, research or citizens."""
    rows = []
    for entry in reversed(runstate.chronicle.entries):
        rows.append({"season": entry.season, "era": sim.ERA_LABEL.get(entry.era, ""), "text": entry.text,
                     "type": "research" if entry.kind == "research" else "events"})
    if _citizens_on():
        for spot in reversed(citizens.get(runstate.campaign.ui)["spots"]):
            rows.append({"season": spot["season"], "era": "", "type": "citizens",
                         "text": f"{spot['name']}: {spot['line']}"})
    rows.sort(key=lambda row: row["season"], reverse=True)
    return json.dumps(rows)


def slot_json():
    """The settlement as a local save slot keeps it: the save itself plus the few facts the load list shows."""
    data = get_state()
    city = (data.get("parked_state") or data["current_state"])["city"]   # forward progress, even while looking back
    return json.dumps({"data": data, "name": settlement_name() or "", "era_label": sim.ERA_LABEL[city["era"]],
                       "season": city["season"], "population": int(city["population"])})


def slot_load(text):
    """Loads a local slot's save. Returns '' on success, otherwise one sentence saying why not."""
    if runstate.watch_active:
        return WATCHING
    try:
        data = json.loads(text)
    except ValueError:
        return "That slot is damaged and cannot be read."
    return "" if load_state(data) else "That slot does not hold a Continuum settlement."


def data_tables():
    """Every building, research node and citizen as plain tables for the Data window: columns plus rows of
    text and numbers (numbers sort as numbers)."""
    state, tree, ui = runstate.state, runstate.tree, runstate.campaign.ui
    effects = current_effects()
    buildings = []
    for station in hamlet.STATIONS:
        if station["kind"] == "town":
            continue
        role, building = station["role"], station["building"]
        card = buildingfacts.card(station["id"], state, tree, effects)
        buildings.append([
            station["label"], sim.ERA_LABEL[station["era"]],
            state.buildings[building] if building else "", state.allocation[role] if role else "",
            sim.BUILDING_COST[building] if building else "",
            "; ".join(card["output"]) if card else "Not reached yet",
        ])
    research_list = []
    for node in tree.nodes.values():
        row = buildingfacts.research_row(tree, state.resources, node)
        research_list.append([node.name, row["era"], node.tier, row["cost"], row["status"], row["effect"]])
    people = []
    if _citizens_on():
        for citizen in citizens.get(ui)["roster"]:
            stage = citizens.stage_of(citizen, state.era)
            people.append([citizen["name"], sim.ERA_LABEL[citizen["born"]], stage["stage"], stage["title"],
                           citizens.bonus_text(stage["bonus"]) or "none"])
    return json.dumps([
        {"id": "buildings", "title": "Buildings", "rows": buildings,
         "columns": ["Building", "Era", "Built", "Workers", "Materials each", "Output now"]},
        {"id": "research", "title": "Research", "rows": research_list,
         "columns": ["Research", "Era", "Tier", "Knowledge cost", "Status", "Effect"]},
        {"id": "citizens", "title": "Citizens", "rows": people,
         "columns": ["Citizen", "Born in", "Stage", "Role", "Bonus"]},
    ])


def era_cards():
    """One card per era for the phone's Look Back: eras that can be opened (with how they stood when left),
    the era being played or looked at, and the ones still ahead."""
    campaign = runstate.campaign
    openable = set(campaign.revisitable_eras())
    cards = []
    for era in sim.ERA_ORDER:
        card = {"era": era, "label": sim.ERA_LABEL[era], "status": "later", "season": None, "population": None}
        if era == runstate.state.era:
            card.update(status="looking" if campaign.revisiting else "now",
                        season=runstate.state.season, population=int(runstate.state.population))
        elif era in openable:
            city = campaign.era_snapshots[era].get("city", {})
            card.update(status="open", season=city.get("season"), population=city.get("population"))
        cards.append(card)
    return json.dumps(cards)


def advance_one_season():
    """One season on request (the phone's pull-down tick and half-asleep button), by the same step the clock takes."""
    if runstate.watch_active:
        return WATCHING
    if runstate.campaign.revisiting is not None:
        return "You are looking back. Return to the present first."
    runstate.season_progress = 0.0
    on_advance_season()
    return f"Season {runstate.state.season} begins."


def inspect_suggestion():
    """One suggested action as JSON (buildingfacts.suggest)."""
    return json.dumps(buildingfacts.suggest(runstate.state, runstate.tree, current_effects()))
