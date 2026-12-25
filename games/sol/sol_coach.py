"""R4-PS-6 this sitting's three goals, PS-8 ask-first suggestions, PS-13 the goals overlay and PS-20 the rescue plan
for a halted world. Nothing here is saved, has a deadline or costs anything to ignore."""

import math

import sol_runstate as runstate
from sol_charter import MISSION_BY_ID, mission_slots
from sol_codex import goals_list
from sol_econ import PRICE_SUM_CAP, recycler_cost
from sol_ft import refuse, view
from sol_rules import LOW_ECOLOGY_THRESHOLD, PLANETS, planet_state
from sol_why import bottleneck, name_of, open_worlds

# --- R4-PS-6 -------------------------------------------------------------------------------------------------------------
MEASURES = {
    "gens": (lambda: runstate.lifetime_generators_built, "Build {n} more generators"),
    "recs": (lambda: runstate.lifetime_recyclers_built, "Build {n} more Recyclers"),
    "made": (lambda: int(runstate.lifetime_resources_mined_by_click + runstate.lifetime_resources_generated_by_automation),
             "Gather {n:,} more of anything"),
    "terra": (lambda: int(sum(planet_state[p]["terraform_progress"] for p in PLANETS)), "Add {n} points of terraforming"),
}
SITTING_SIZES = {"quick": [("gens", 5), ("recs", 2), ("made", 300)], "long": [("gens", 25), ("made", 5000), ("terra", 80)]}
_sitting = {}  # {"size", "start": {measure: value}}; this visit only


def _start_sitting(size):
    if size not in SITTING_SIZES:
        return refuse("Pick Quick or Long.")
    _sitting.clear()
    _sitting.update(size=size, start={key: MEASURES[key][0]() for key, _n in SITTING_SIZES[size]})
    return ""


def sitting_goals():
    if not _sitting:
        return []
    goals = []
    for key, need in SITTING_SIZES[_sitting["size"]]:
        have = max(0, MEASURES[key][0]() - _sitting["start"][key])
        goals.append({"text": MEASURES[key][1].format(n=need), "have": min(have, need), "need": need, "done": have >= need})
    return goals


def _sitting_data():
    goals = sitting_goals()
    return {"size": _sitting.get("size", ""), "goals": goals, "won": bool(goals) and all(g["done"] for g in goals)}


view("sitting", _sitting_data, start=_start_sitting)


# --- R4-PS-13 --------------------------------------------------------------------------------------------------------------
def _goals_data():
    ahead = [g for g in goals_list() if g["current"] < g["target"]]
    return {
        "next": [{"text": g["label"], "have": g["current"], "need": g["target"]} for g in ahead[:5]],
        "charter": [MISSION_BY_ID[m]["label"] for m in mission_slots if m in MISSION_BY_ID],
        "sitting": sitting_goals(),
    }


view("goals", _goals_data)


# --- R4-PS-8 ---------------------------------------------------------------------------------------------------------------
def suggestion():
    planet = runstate.current_planet if runstate.current_planet in PLANETS else "Earth"
    entry = bottleneck(planet)
    if "holding this world back" in entry["text"]:
        others = [bottleneck(p) for p in open_worlds() if p != planet and planet_state[p]["generator_count"] == 0]
        if others:
            entry = others[0]
    return f"{name_of(entry['world'])}: {entry['fix']}"


view("suggest", lambda: {"text": suggestion()})


# --- R4-PS-20 ----------------------------------------------------------------------------------------------------------------
PLAN_NAME = "Plan Greenshoot"
_in_plan = set()  # worlds whose plan is showing (until they are back over 10%)


def recyclers_needed(planet):
    """Enough Recyclers to outweigh the miners (each restores twice what one miner takes)."""
    return planet_state[planet]["generator_count"] // 2 + 1


def rescue_plan():
    for planet in open_worlds():
        eco = planet_state[planet]["ecology_health"]
        if eco <= 0:
            _in_plan.add(planet)
        elif eco >= LOW_ECOLOGY_THRESHOLD:
            _in_plan.discard(planet)
    if not _in_plan:
        return None
    planet = next(p for p in PLANETS if p in _in_plan)
    state, cfg = planet_state[planet], PLANETS[planet]
    more = max(0, recyclers_needed(planet) - state["recycler_count"])
    cost = sum(recycler_cost(planet, i) for i in range(min(more, PRICE_SUM_CAP)))
    have = math.floor(state["resource_count"] + 1e-9)
    return {
        "name": PLAN_NAME, "world": planet, "worldName": name_of(planet),
        "steps": [
            {"text": f"Mine {cfg['resource_name']} by hand until you hold {cost} (you have {have}). Mining by hand always works.",
             "done": have >= cost},
            {"text": f"Build {more} Recycler{'s' if more != 1 else ''} so healing outweighs the machines." if more
                     else "Enough Recyclers are built.", "done": more == 0},
            {"text": f"Watch ecology climb back over {int(LOW_ECOLOGY_THRESHOLD)}% (now {round(state['ecology_health'])}%). "
                     "Production then restarts by itself.", "done": False},
        ],
    }


view("greenshoot", lambda: {"plan": rescue_plan()})
