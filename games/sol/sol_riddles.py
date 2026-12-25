"""R4-PS-10: six riddle achievements. Each description is a short cryptic line about a place; once met it stays met."""

from sol_ft import campaign_only, clean_ids, field, on_campaign, state, tick_hooks
from sol_rules import planet_state

RIDDLES = {  # achievement id: test
    "riddle_long_day": lambda: planet_state["Venus"]["generator_count"] >= 3 and planet_state["Venus"]["ecology_health"] >= 90,
    "riddle_cold_heart": lambda: planet_state["Pluto"]["generator_count"] >= 8,
    "riddle_great_mountain": lambda: planet_state["Mars"]["terraform_progress"] >= 50,
    "riddle_footprints": lambda: planet_state["Moon"]["generator_count"] >= 3
    and planet_state["Moon"]["recycler_count"] > planet_state["Moon"]["generator_count"],
    "riddle_shepherds": lambda: planet_state["SaturnMoons"].get("sky_city_count", 0) >= 1,
    "riddle_rubble": lambda: bool(planet_state["AsteroidBelt"]["trade_routes"].get("Earth")),
}

field("riddles_solved", list, clean_ids(list(RIDDLES)))


def riddle_met(riddle_id):
    if on_campaign() and riddle_id not in state["riddles_solved"] and RIDDLES[riddle_id]():
        state["riddles_solved"].append(riddle_id)
    return riddle_id in state["riddles_solved"]


@campaign_only
def check_riddles():
    for riddle_id in RIDDLES:
        riddle_met(riddle_id)


tick_hooks.append(check_riddles)

RIDDLE_CHECKS = {riddle_id: (lambda i=riddle_id: riddle_met(i)) for riddle_id in RIDDLES}
