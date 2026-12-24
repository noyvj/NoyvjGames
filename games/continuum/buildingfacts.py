"""Continuum -- what one building says about itself (R4-COPC-2/3, R4-COMO-1).

Pure data, no DOM. The hover card, the right-click menu and the phone's tap sheet all show this, so it is computed
once here. Every number is read from the simulation itself: a copy of the settlement is run one season (or has a
capacity read) with and without the building and its workers, so a figure can never disagree with what the game does.
A "station" is one clickable building from hamlet.py (a workplace, a structure, or both).
"""

import copy

import hamlet
import research
import sim
import sustainability

# Which research effects improve each station, used by "Show its research".
EFFECTS_BY_STATION = {
    "shelter": ("housing_bonus",),
    "granary": ("food_storage_bonus",),
    "fire_circle": ("culture_bonus", "knowledge_mult", "equity_bonus"),
    "knapping": ("tool_yield_mult",),
    "foragers": ("food_yield_mult", "extraction_efficiency", "regen_mult"),
    "gatherers": ("materials_yield_mult", "extraction_efficiency"),
    "farm": ("food_yield_mult", "surplus_conversion_bonus"),
    "canal": ("canal_yield_bonus",),
    "public_works": ("public_works_bonus",),
    "guildhall": ("tool_yield_mult", "public_works_bonus"),
    "factory": ("materials_yield_mult", "pollution_output_mult"),
    "sanitation": ("sanitation_bonus", "pollution_output_mult"),
    "planners": ("sprawl_output_mult", "transit_bonus"),
    "transit": ("transit_bonus", "sprawl_output_mult"),
    "rings": ("habitat_layout_bonus",),
    "relay": ("relay_bonus",),
    "town_centre": ("equity_bonus", "resilience_bonus"),
}

# (metric id, label, unit multiplier). Differences below the threshold are left out.
METRICS = (
    ("food", "food gathered per season", 1.0),
    ("materials", "materials gathered per season", 1.0),
    ("tools", "tools made per season", 1.0),
    ("knowledge", "knowledge per season", 1.0),
    ("housing", "shelter places", 1.0),
    ("storage", "food storage", 1.0),
    ("culture", "people the gathering spaces serve", 1.0),
    ("yield", "of the land's sustainable yield", 1.0),
    ("pollution", "points of pollution per season", 100.0),
    ("sprawl", "points of sprawl per season", 100.0),
    ("public_works", "people covered by public works", 1.0),
    ("habitat", "habitat places", 1.0),
    ("score", "sustainability points", 1.0),
)


def _variant(state, role=None, building=None, workers=None, built=None):
    """A copy of `state` with the role's workers and/or the building's count replaced."""
    probe = copy.deepcopy(state)
    if role and workers is not None:
        probe.allocation[role] = max(0, workers)
    if building and built is not None:
        probe.buildings[building] = max(0, built)
    return probe


def measures(state, effects=None):
    """The numbers this settlement produces or holds right now. Never changes `state`."""
    probe = copy.deepcopy(state)
    report = probe.advance_season(effects)
    era = sim.era_index(state.era)
    return {
        "food": float(report["food_gathered"]),
        "materials": float(report["materials_gathered"]),
        "tools": float(report["tools_made"]),
        "knowledge": float(probe.resources["knowledge"] - state.resources["knowledge"]),
        "housing": float(state.housing_capacity(effects)),
        "storage": float(state.food_storage_capacity(effects)),
        "culture": float(state.culture_capacity(effects)),
        "yield": float(state.sustainable_yield(effects)),
        "pollution": float(probe.pollution - state.pollution),
        "sprawl": float(probe.sprawl - state.sprawl),
        "public_works": float(state.public_works_coverage(effects)) if era >= sim.era_index("medieval") else 0.0,
        "habitat": float(state.habitat_capacity(effects)) if era >= sim.era_index("space") else 0.0,
        "score": float(sustainability.score(state, effects)),
    }


def differences(before, after):
    """['+4.0 shelter places', ...] for every measure that differs by at least 0.05."""
    lines = []
    for key, label, scale in METRICS:
        delta = (after[key] - before[key]) * scale
        if abs(delta) >= 0.05:
            text = f"{delta:+.1f}"
            text = text[:-2] if text.endswith(".0") else text
            lines.append(f"{text} {label}")
    return lines


def output_lines(state, effects, role, building):
    """What the workers and structures of this station add to the settlement right now."""
    workers = state.allocation[role] if role else 0
    built = state.buildings[building] if building else 0
    if not workers and not built:
        return []
    without = _variant(state, role, building, workers=0, built=0)
    return differences(measures(without, effects), measures(state, effects))


def next_step(state, effects, role, building):
    """(title, [difference lines]) for the next upgrade: one more structure, or one more worker."""
    if building:
        cost = sim.BUILDING_COST[building]
        have = state.resources["materials"]
        title = f"Build one more ({cost:.0f} materials)"
        if have < cost:
            title += f", {cost - have:.0f} more needed"
        more = _variant(state, role, building, built=state.buildings[building] + 1)
        return title, differences(measures(state, effects), measures(more, effects))
    if role:
        if state.idle_workers() <= 0:
            return "Add a worker: nobody is idle", []
        more = _variant(state, role, workers=state.allocation[role] + 1)
        return "Add one worker", differences(measures(state, effects), measures(more, effects))
    return "", []


def related_research(tree, station_id):
    """Visible research nodes that improve this station, cheapest tier first."""
    wanted = EFFECTS_BY_STATION.get(station_id, ())
    return [n for n in tree.visible_nodes() if any(key in n.effects for key in wanted)]


def research_row(tree, resources, node):
    known = tree.is_researched(node.node_id)
    reasons = [] if known else tree.missing_requirements(node.node_id)
    return {
        "id": node.node_id,
        "name": node.name,
        "era": sim.ERA_LABEL[node.era],
        "effect": research.describe_effects(node),
        "cost": tree.cost_of(node.node_id),
        "status": "known" if known else ("locked" if reasons else "available"),
        "affordable": tree.can_afford(node.node_id, resources),
        "reason": " ".join(reasons),
    }


def research_rows(tree, resources, station_id):
    return [research_row(tree, resources, node) for node in related_research(tree, station_id)]


def card(station_id, state, tree, effects):
    """Everything the hover card / tap sheet shows for one station, or None for an unknown or locked one."""
    station = hamlet.STATIONS_BY_ID.get(station_id)
    if station is None or sim.era_index(station["era"]) > sim.era_index(state.era):
        return None
    view = hamlet.station_view(station, state, effects)
    role, building = station["role"], station["building"]
    data = {
        "id": station_id,
        "name": station["label"],
        "emoji": station["emoji"],
        "blurb": station["blurb"],
        "era": station["era"],
        "era_label": sim.ERA_LABEL[station["era"]],
        "kind": station["kind"],
        "facts": [],
        "output": [],
        "next_title": "",
        "next": [],
        "can_assign": bool(role) and state.idle_workers() > 0,
        "can_unassign": view["can_unassign"],
        "can_build": view["can_build"],
        "has_role": bool(role),
        "has_building": bool(building),
        "cost": sim.BUILDING_COST[building] if building else None,
    }
    if station["kind"] == "town":
        data["facts"] = [f"{sim.ERA_LABEL[state.era]} era, season {state.season}", f"{state.idle_workers()} idle"]
        data["output"] = [f"Knowledge in store: {state.resources['knowledge']:.1f}"]
        return data
    if building:
        data["facts"].append(f"{state.buildings[building]} built")
    if role:
        data["facts"].append(f"{state.allocation[role]} {sim.ROLE_LABEL[role].lower()} working")
        data["facts"].append(f"{state.idle_workers()} idle")
    data["output"] = output_lines(state, effects, role, building)
    data["next_title"], data["next"] = next_step(state, effects, role, building)
    best = [n for n in related_research(tree, station_id) if tree.is_available(n.node_id)]
    if best:
        data["research_hint"] = f"Research that helps: {best[0].name} ({tree.cost_of(best[0].node_id):g} knowledge)"
    return data


def suggest(state, tree, effects):
    """One sensible thing to do now, for the phone's half-asleep mode: {"text", "action", "id"}. The action is
    "build" or "assign" (id = a station), "study" (id = a research node) or "" when nothing is urgent."""
    def say(text, action="", item=""):
        return {"text": text, "action": action, "id": item}

    population = state.population
    if population >= state.housing_capacity(effects) and state.can_build("shelter"):
        return say("Shelter is full. Build one.", "build", "shelter")
    if state.idle_workers() > 0:
        if state.resources["food"] < population * 2:
            return say("Food is running low. Send an idle person to gather some.", "assign", "foragers")
        return say("Someone is idle. Send them for materials.", "assign", "gatherers")
    if state.resources["food"] >= state.food_storage_capacity(effects) and state.can_build("granary"):
        return say("The stores are full. Build a storage pit.", "build", "granary")
    if state.culture_capacity(effects) < population and state.can_build("hearth"):
        return say("The fire circle is crowded. Build another.", "build", "fire_circle")
    ready = [n for n in tree.visible_nodes()
             if tree.is_available(n.node_id) and tree.can_afford(n.node_id, state.resources)]
    if ready:
        return say(f"You can study {ready[0].name} now.", "study", ready[0].node_id)
    return say("Nothing needs you. Let the season pass.")
