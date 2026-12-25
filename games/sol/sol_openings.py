"""R4-SO-11 (start on Mars or Venus) and R4-PS-9 (the express opening), both picked on the New Game screen. The rules that
differ (home purse, open worlds, first-level research price) live beside `opening` in sol_ft."""

import sol_runstate as runstate
from sol_ft import HOME_STARTS, OPENINGS, refuse, state, view, world_open
from sol_rules import PLANETS, RESEARCH_NODES, planet_state, researched_nodes
from sol_run import _full_render

# R4-SO-11: the fixed starting kits. Mars has stock and one machine; Venus has less stock and more machines already
# running, so its first choice is Recyclers or more Scrubbers rather than a first machine.
START_KITS = {
    "mars": {"resource_count": 40.0, "generator_count": 1, "recycler_count": 1},
    "venus": {"resource_count": 10.0, "generator_count": 3, "recycler_count": 2},
}


def is_untouched():
    """A game nothing has happened in yet."""
    return (not researched_nodes and not runstate.any_generator_ever_built and not runstate.total_manual_clicks
            and not state["opening"] and all(planet_state[p]["resource_count"] == 0 for p in PLANETS))


def _start(kind):
    if kind not in OPENINGS or not is_untouched():
        return refuse("An opening is chosen on a new game.")
    state["opening"] = kind
    world = HOME_STARTS.get(kind)
    if world:
        planet_state[world].update(START_KITS[kind])
        runstate.any_generator_ever_built = True  # the kit counts: "Off the Grid" is not handed out
        runstate.unlocked_bodies = {world}
        runstate.visited_bodies = {world}
        runstate.current_planet = world
    else:
        planet_state["Earth"]["resource_count"] = 10.0
    _full_render()
    if not world:
        return "Quick start: follow the coach line."
    return f"{world} start: research is paid in {PLANETS[world]['resource_name']}."


def coach_step():
    """The express opening's one next step, or "" when the lesson is over."""
    if state["opening"] != "express":
        return ""
    earth = planet_state["Earth"]
    if runstate.completed_tiers:
        if runstate.current_planet == "Earth" and len(runstate.visited_bodies) < 2:
            return "The Moon and Mars are open. Travel to one: your second system starts there."
        return ""
    if earth["generator_count"] == 0:
        return ("Buy your first Auto-Miner." if earth["resource_count"] >= 10
                else "Mine 10 Iron by hand with the Mine button.")
    if earth["recycler_count"] == 0:
        return "Build a Recycler: it keeps ecology up while the miners work."
    if earth["generator_count"] < 4:
        return "Buy a few more Auto-Miners. A Recycler for every two of them keeps things clean."
    done = sum(1 for n in RESEARCH_NODES if n["tier"] == 0 and n["id"] in researched_nodes)
    total = sum(1 for n in RESEARCH_NODES if n["tier"] == 0)
    return f"Research Near Bodies ({done} of {total} nodes). Its last node opens the Moon and Mars."


view("openings", lambda: {"opening": state["opening"], "home": HOME_STARTS.get(state["opening"], "Earth"),
                          "coach": coach_step(), "earth": world_open("Earth")}, start=_start)
