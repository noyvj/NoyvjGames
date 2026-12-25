"""Read-only facts and a few actions for the extra page scripts (Desktop tools and phone views, ui-common.js):
one JSON snapshot of the worlds, income per second split by source, and thin wrappers around existing player actions.
Imported late: nothing here is saved."""

import json

import sol_runstate as runstate
from sol_ft import factor, factors, prefs
from sol_actions import _travel_to
from sol_charter import stamp_bonus
from sol_codex import goals_list
from sol_econ import (
    _yield_multiplier, production_multiplier, purchase_plan, research_node_cost, research_node_status,
    update_resource_display,
)
from sol_overview import update_overview_display
from sol_panels import update_governor_report_display
from sol_planner import _add_build_step, update_build_plan_display
from sol_rhythm import CHAINS
from sol_rules import (
    BUILD_PLAN_MAX_LEN, PLANETS, PLANET_DISPLAY_NAMES, RESEARCH_NODES, RESEARCH_TIERS, SPECIALIZATION_OUTPUT_BONUS,
    TERRAFORM_MAX, _specialization, build_plan, planet_state, prestige_has, researched_nodes,
)
from sol_runmods import anomaly_factor, megaproject_factor, sky_city_bonus_per_city
from sol_scarcity import scarcity_yield


def unlock_order():
    """Worlds in the order they are unlocked: Earth, then each research level's destinations."""
    order = ["Earth"]
    for tier in RESEARCH_TIERS:
        order.extend(p for p in tier["unlocks"] if p in PLANETS and p not in order)
    return order


def income_sources(planet):
    """[[label, per second], ...] that add up to what _simulate_planet produces; bonuses are the extra each adds."""
    state = planet_state[planet]
    running = state["generator_count"] * PLANETS[planet]["generator_rate"]
    if not running:
        return []
    sources = [[PLANETS[planet]["generator_singular"] + "s", running]]
    spec = _specialization(planet)
    for label, multiplier in (
        ("Sky Cities", 1 + sky_city_bonus_per_city(planet) * state.get("sky_city_count", 0)
         * factor("sky", planet)),
        ("Research and Prestige", _yield_multiplier()),
        ("Events and megaprojects", anomaly_factor("produce") * megaproject_factor("produce")),
        ("Charter stamps", 1 + stamp_bonus(planet)),
        ("Scarcity Run", scarcity_yield(planet)),
        ("Output focus", 1 + SPECIALIZATION_OUTPUT_BONUS if spec == "output" else 1),
        ("Governor's mandate", 1.2 if prestige_has("governors_mandate") and planet != runstate.current_planet else 1),
        ("Ecology penalty", production_multiplier(planet)),
        *factors("yield", planet),
    ):
        extra = running * (multiplier - 1)
        if abs(extra) > 1e-9:
            sources.append([label, extra])
        running *= multiplier
    return sources


def _world(planet):
    cfg, state = PLANETS[planet], planet_state[planet]
    sources = income_sources(planet)
    return {
        "key": planet,
        "name": PLANET_DISPLAY_NAMES.get(planet, planet),
        "resource": cfg["resource_name"],
        "unlocked": planet == "Earth" or planet in runstate.unlocked_bodies,
        "current": planet == runstate.current_planet,
        "count": state["resource_count"],
        "terraform": state["terraform_progress"],
        "ecology": state["ecology_health"],
        "generators": state["generator_count"],
        "recyclers": state["recycler_count"],
        "routes": sum(state["trade_routes"].values()),
        "skyCities": state.get("sky_city_count", 0),
        "generatorName": cfg["generator_singular"],
        "generatorRate": cfg["generator_rate"],
        "recyclerRate": cfg["recycler_restore_per_sec"],
        "generatorCost": purchase_plan(planet, "generator")[1],
        "recyclerCost": purchase_plan(planet, "recycler")[1],
        "sources": sources,
        "rate": sum(value for _label, value in sources),
    }


def ui_data_json():
    goal = next((g for g in goals_list() if g["current"] < g["target"]), None)
    return json.dumps({
        "worlds": [_world(p) for p in unlock_order()],
        "goal": goal and {"label": goal["label"], "current": goal["current"], "target": goal["target"]},
        "finished": sum(1 for p in PLANETS if planet_state[p]["terraform_progress"] >= TERRAFORM_MAX),
        "researched": len(researched_nodes),
        "research": [
            {"id": n["id"], "name": n["name"], "status": research_node_status(n), "cost": research_node_cost(n)}
            for n in RESEARCH_NODES
        ],
    })


def ui_set_calm(on):
    runstate.calm_mode = bool(on)


def ui_set_compact(on):
    runstate.compact_numbers = bool(on)
    for planet in PLANETS:
        update_resource_display(planet)


def ui_set_collapse(on):
    prefs["collapse_done"] = bool(on)
    update_overview_display()


def ui_load_count():
    return runstate.load_count


def ui_travel(planet):
    """The same travel as the buttons; False when the world is locked."""
    if planet not in PLANETS:
        return False
    moved = _travel_to(planet)
    update_overview_display()
    update_governor_report_display()
    return bool(moved)


def ui_plan_step(text):
    """Adds a Build Plan step once. False when it is already there or the plan is full."""
    text = str(text).strip()[:BUILD_PLAN_MAX_LEN]
    if any(step["text"] == text for step in build_plan):
        return False
    added = _add_build_step(text)
    update_build_plan_display()
    return added


def ui_plan_remove(text):
    for index, step in enumerate(build_plan):
        if step["text"] == text:
            del build_plan[index]
            update_build_plan_display()
            return True
    return False


def ui_chains_for(kind, planet):
    """Positions (in the Chain Reactions page's order) of the chains that use this action on this world."""
    return json.dumps([
        index for index, chain in enumerate(CHAINS)
        if any(step == kind and where in (None, "*", planet) for step, where in chain["steps"])
    ])
