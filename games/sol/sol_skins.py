"""R4-SO-15: interface colour themes named after worlds, each unlocked by finishing that world."""

from sol_ft import campaign_only, clean_ids, field, state, tick_hooks, view
from sol_overview import THEME_NAMES
from sol_rules import PLANETS, TERRAFORM_MAX, planet_state

field("themes_unlocked", list, clean_ids(PLANETS))


@campaign_only
def _unlock_finished():
    for planet in PLANETS:
        if planet_state[planet]["terraform_progress"] >= TERRAFORM_MAX and planet not in state["themes_unlocked"]:
            state["themes_unlocked"].append(planet)


tick_hooks.append(_unlock_finished)


def _themes_data():
    return {"themes": [{"key": p, "name": THEME_NAMES[p], "open": p in state["themes_unlocked"]} for p in PLANETS]}


view("themes", _themes_data)
