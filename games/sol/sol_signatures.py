"""R4-SO-3: one signature building per world, each with its own small rule that only touches that world (La34)."""

from sol_econ import update_ecology_display, update_generator_display, update_resource_display, update_trade_display
from sol_ft import add_hook, clean_ids, field, refuse, reset_hooks, state, view, world_key
from sol_rules import PLANETS, planet_state
from sol_why import name_of, open_worlds

SIGNATURE_COST = 200
SIGNATURES = {  # world: (name, bonus kind, factor, what it does)
    "Earth": ("Seed Vault", "restore", 1.10, "Recyclers on Earth restore 10% more."),
    "Mars": ("Ice Foundry", "generator_cost", 0.90, "Auto-Extractors on Mars cost 10% less."),
    "Moon": ("Mass Driver", "yield", 1.10, "The Moon makes 10% more Regolith."),
    "Venus": ("Scrubber Spire", "decay", 0.90, "Venus loses ecology 10% more slowly."),
    "AsteroidBelt": ("Tether Yard", "route_cost", 0.90, "Trade routes from the Belt cost 10% less."),
    "Pluto": ("Long Night Archive", "terraform", 1.10, "Pluto terraforms 10% faster."),
    "JupiterMoons": ("Storm Anchor", "sky", 1.10, "Sky Cities on Jupiter's moons give a 10% bigger bonus."),
    "SaturnMoons": ("Ring Skimmer", "recycler_cost", 0.90, "Recyclers on Saturn's moons cost 10% less."),
}

field("signatures", list, clean_ids(SIGNATURES), keep=False)

for _world, (_name, _kind, _factor, _text) in SIGNATURES.items():
    add_hook(_kind, _name, lambda planet, w=_world, m=_factor: m if planet == w and w in state["signatures"] else 1)


def _remove(planet):
    if planet in state["signatures"]:
        state["signatures"].remove(planet)


reset_hooks.append(_remove)


def _build(text):
    world = world_key(text)
    if world is None or world not in open_worlds():
        return refuse("That world is not open yet.")
    if world in state["signatures"]:
        return refuse("Already built.")
    store = planet_state[world]
    if store["resource_count"] < SIGNATURE_COST:
        return refuse(f"It needs {SIGNATURE_COST} {PLANETS[world]['resource_name']}.")
    store["resource_count"] -= SIGNATURE_COST
    state["signatures"].append(world)
    for planet in PLANETS:
        update_resource_display(planet)
        update_generator_display(planet)
        update_ecology_display(planet)
        update_trade_display(planet)
    return f"{SIGNATURES[world][0]} built on {name_of(world)}."


def _signature_data():
    opened = open_worlds()
    return {"worlds": [{
        "key": w, "world": name_of(w), "name": SIGNATURES[w][0], "text": SIGNATURES[w][3], "built": w in state["signatures"],
        "cost": SIGNATURE_COST, "resource": PLANETS[w]["resource_name"], "open": w in opened,
        "can": w in opened and planet_state[w]["resource_count"] >= SIGNATURE_COST,
    } for w in SIGNATURES]}


view("signatures", _signature_data, build=_build)
