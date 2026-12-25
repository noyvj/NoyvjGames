"""R4-PS-3: three ways to finish the system, each a goal list built from things the game already counts, with a badge
for a full list (La1). All three are open at once, in any order; nothing locks and no number changes."""

import sol_runstate as runstate
from sol_depot import shipment_hooks
from sol_ft import campaign_only, clean_ids, clean_int, field, state, tick_hooks, view
from sol_rules import PLANETS, planet_state


def _worlds_with(test):
    return sum(1 for p in PLANETS if test(planet_state[p]))


def _destinations():
    return len({d for p in PLANETS for d, n in planet_state[p]["trade_routes"].items() if n > 0})


STYLES = {  # id: (style name, badge name, [(goal id, words, have, need)])
    "miner": ("Hands-on miner", "Calloused Glove", [
        ("m_click100", "Mine by hand 100 times", lambda: runstate.total_manual_clicks, 100),
        ("m_click1000", "Mine by hand 1,000 times", lambda: runstate.total_manual_clicks, 1000),
        ("m_hand500", "Gather 500 by hand", lambda: int(runstate.lifetime_resources_mined_by_click), 500),
        ("m_streak", "Keep a clicking rhythm of 20", lambda: runstate.best_click_streak, 20),
        ("m_labour", "Hold 100 Iron before any machine", lambda: int(runstate.manual_labor_hit), 1),
        ("m_worlds", "Do 10 things by hand on 3 worlds", lambda: _worlds_with(lambda s: s["player_actions"] >= 10), 3),
    ]),
    "trader": ("Trade baron", "Brass Ledger", [
        ("t_first", "Build a trade route", lambda: runstate.lifetime_trade_routes_built, 1),
        ("t_ten", "Build 10 trade routes", lambda: runstate.lifetime_trade_routes_built, 10),
        ("t_three", "Ship to 3 different worlds at once", _destinations, 3),
        ("t_depot", "Park 3 loads in the depot", lambda: state["depot_shipments"], 3),
        ("t_relief", "Answer 3 relief requests", lambda: len(state["relief_done"]), 3),
        ("t_sky", "Build 2 Sky Cities", lambda: runstate.lifetime_sky_cities_built, 2),
    ]),
    "overseer": ("Hands-off overseer", "Quiet Chair", [
        ("o_first", "Let the Governor buy something", lambda: runstate.governor_purchase_count, 1),
        ("o_hundred", "Let the Governor buy 100 things", lambda: runstate.governor_purchase_count, 100),
        ("o_away", "Gather 2,000 while you were elsewhere",
         lambda: int(sum(planet_state[p]["governed_resource_generated"] for p in PLANETS)), 2000),
        ("o_visit", "Visit 4 worlds", lambda: len(runstate.visited_bodies), 4),
        ("o_personality", "Give a world its own Governor", lambda: _worlds_with(lambda s: s["governor_personality"] != "default"), 1),
        ("o_four", "Run machines on 4 worlds", lambda: _worlds_with(lambda s: s["generator_count"] > 0), 4),
    ]),
}
GOAL_IDS = [goal[0] for _n, _b, goals in STYLES.values() for goal in goals]

field("style_goals", list, clean_ids(GOAL_IDS))
field("depot_shipments", lambda: 0, clean_int(10 ** 9))


@campaign_only
def _count_shipment(_world):
    state["depot_shipments"] += 1


shipment_hooks.append(_count_shipment)


@campaign_only
def check_styles():
    """A goal once reached stays reached."""
    for _name, _badge, goals in STYLES.values():
        for goal_id, _words, have, need in goals:
            if goal_id not in state["style_goals"] and have() >= need:
                state["style_goals"].append(goal_id)


tick_hooks.append(check_styles)


def _style_data():
    check_styles()
    done = state["style_goals"]
    return {"styles": [{
        "id": key, "name": name, "badge": badge, "earned": all(g[0] in done for g in goals),
        "goals": [{"text": words, "done": goal_id in done, "have": need if goal_id in done else min(int(have()), need),
                   "need": need} for goal_id, words, have, need in goals],
    } for key, (name, badge, goals) in STYLES.items()]}


view("styles", _style_data)
