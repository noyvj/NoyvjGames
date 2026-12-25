"""R4-PS-28: a recipe book, handed to you whole. Each conversion chain shows every step; making a step spends that
world's stock and ticks it for good. It is a collection: nothing here changes production."""

import math

from sol_econ import update_resource_display
from sol_ft import clean_ids, field, refuse, state, view, world_open
from sol_rules import PLANET_DISPLAY_NAMES, PLANETS, planet_state

# (id, name, note on the real chemistry, [(what you make, world whose stock it costs, amount)])
RECIPES = [
    ("fuel", "Ice to Water to Fuel", "Electricity splits water into hydrogen and oxygen, a common rocket pair.",
     [("Water", "Mars", 50), ("Hydrogen and oxygen", "Mars", 100)]),
    ("methane", "Water and air to Methane", "The Sabatier reaction turns hydrogen and carbon dioxide into methane and water.",
     [("Hydrogen", "Mars", 80), ("Methane fuel", "Mars", 150)]),
    ("brick", "Dust to Brick", "Heating loose regolith until the grains stick is called sintering.",
     [("Sieved dust", "Moon", 60), ("Sintered brick", "Moon", 120)]),
    ("air", "Soil to Air", "Molten lunar soil gives up oxygen when a current is passed through it.",
     [("Molten soil", "Moon", 150), ("Breathable oxygen", "Moon", 250)]),
    ("steel", "Iron to Steel", "Steel is iron with a little carbon; here the carbon comes from split methane.",
     [("Pig iron", "Earth", 100), ("Carbon", "SaturnMoons", 100), ("Steel", "Earth", 200)]),
    ("concrete", "Sulfur to Concrete", "Melted sulfur can bind grit into concrete without any water.",
     [("Molten sulfur", "Venus", 80), ("Sulfur concrete", "Venus", 160)]),
    ("catalyst", "Platinum to Catalyst", "A thin coat of platinum speeds reactions without being used up.",
     [("Refined platinum", "AsteroidBelt", 120), ("Catalyst mesh", "AsteroidBelt", 240)]),
    ("plastic", "Tholins to Feedstock", "Tholins are tangled organic compounds; treating them as feedstock is a guess, not yet done.",
     [("Washed tholins", "Pluto", 100), ("Organic feedstock", "Pluto", 200)]),
    ("charge", "Helium-3 to Fusion Charge", "Helium-3 fusion with deuterium is studied but not yet a working power source.",
     [("Deuterium", "Mars", 200), ("Chilled helium-3", "JupiterMoons", 200), ("Fusion charge", "JupiterMoons", 300)]),
]
RECIPE_BY_ID = {r[0]: r for r in RECIPES}
STEP_IDS = [f"{r[0]}:{i}" for r in RECIPES for i in range(len(r[3]))]

field("recipe_steps", list, clean_ids(STEP_IDS))


def steps_done(recipe_id):
    return next((i for i in range(len(RECIPE_BY_ID[recipe_id][3])) if f"{recipe_id}:{i}" not in state["recipe_steps"]),
                len(RECIPE_BY_ID[recipe_id][3]))


def _make(recipe_id):
    if recipe_id not in RECIPE_BY_ID or steps_done(recipe_id) >= len(RECIPE_BY_ID[recipe_id][3]):
        return refuse("That chain is already made.")
    i = steps_done(recipe_id)
    product, world, amount = RECIPE_BY_ID[recipe_id][3][i]
    resource = PLANETS[world]["resource_name"]
    if not world_open(world) or planet_state[world]["resource_count"] < amount:
        return refuse(f"It needs {amount} {resource} on {PLANET_DISPLAY_NAMES.get(world, world)}.")
    planet_state[world]["resource_count"] -= amount
    state["recipe_steps"].append(f"{recipe_id}:{i}")
    update_resource_display(world)
    return f"Made: {product}."


def _recipe_data():
    recipes = []
    for recipe_id, name, note, steps in RECIPES:
        done = steps_done(recipe_id)
        rows = []
        for i, (product, world, amount) in enumerate(steps):
            rows.append({
                "product": product, "resource": PLANETS[world]["resource_name"], "amount": amount,
                "world": PLANET_DISPLAY_NAMES.get(world, world), "done": i < done, "next": i == done,
                "can": world_open(world) and math.floor(planet_state[world]["resource_count"]) >= amount,
            })
        recipes.append({"id": recipe_id, "name": name, "note": note, "steps": rows, "made": done == len(steps)})
    return {"made": sum(1 for r in recipes if r["made"]), "total": len(RECIPES), "recipes": recipes}


view("recipes", _recipe_data, make=_make)
