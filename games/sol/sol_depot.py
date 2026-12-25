"""R4-SO-2: the orbital depot, a shared warehouse. Parked surplus is held as cargo; another world draws it as its own
resource. A shipment keeps 70% of what was parked (La61); travel stays free."""

import math

from sol_econ import update_resource_display
from sol_ft import clean_int, factor, field, is_number, refuse, state, view, world_key
from sol_rules import PLANETS, planet_state
from sol_why import name_of, open_worlds

DEPOT_BASE_CAP = 200
DEPOT_MAX_LEVEL = 6
DEPOT_BASE_UPGRADE = 150  # Iron, doubling with each level
DEPOT_KEEP = 0.70
AMOUNTS = ("10", "50", "all")

field("depot_cargo", lambda: 0.0, lambda v: round(float(v), 3) if is_number(v, 0, DEPOT_BASE_CAP * 2 ** DEPOT_MAX_LEVEL) else None,
      keep=False)
field("depot_level", lambda: 0, clean_int(DEPOT_MAX_LEVEL), keep=False)


def depot_cap():
    return DEPOT_BASE_CAP * 2 ** state["depot_level"]


def depot_keep():
    """The share of a parked load that arrives: 70%, more while a transfer window is booked."""
    return min(1.0, DEPOT_KEEP * factor("depot", "Earth"))


def depot_open():
    return len(open_worlds()) >= 2


def _split(text):
    world, _, amount = text.partition(":")
    return world_key(world), amount if amount in AMOUNTS else None


def _park(text):
    world, amount = _split(text)
    if not depot_open() or world not in open_worlds() or amount is None:
        return refuse("The depot needs two open worlds.")
    store = planet_state[world]
    have = math.floor(store["resource_count"] + 1e-9)
    room = depot_cap() - state["depot_cargo"]
    keep = depot_keep()
    take = min(have if amount == "all" else int(amount), have, math.ceil(room / keep - 1e-9) if room > 1e-9 else 0)
    if take <= 0:
        return refuse("The depot is full." if room <= 1e-9 else f"Nothing to park on {name_of(world)}.")
    arrived = min(room, take * keep)
    store["resource_count"] -= take
    state["depot_cargo"] = round(state["depot_cargo"] + arrived, 3)
    for hook in shipment_hooks:
        hook(world)
    update_resource_display(world)
    return f"Parked {take} {PLANETS[world]['resource_name']}: {round(arrived, 1)} cargo arrived."


def _draw(text):
    world, amount = _split(text)
    if not depot_open() or world not in open_worlds() or amount is None:
        return refuse("The depot needs two open worlds.")
    give = state["depot_cargo"] if amount == "all" else min(float(amount), state["depot_cargo"])
    if give <= 0:
        return refuse("The depot is empty.")
    planet_state[world]["resource_count"] += give
    state["depot_cargo"] = round(state["depot_cargo"] - give, 3)
    update_resource_display(world)
    return f"{name_of(world)} received {round(give, 1)} {PLANETS[world]['resource_name']}."


def upgrade_cost():
    return DEPOT_BASE_UPGRADE * 2 ** state["depot_level"]


def _upgrade(_text):
    earth = planet_state["Earth"]
    if state["depot_level"] >= DEPOT_MAX_LEVEL:
        return refuse("The depot is as big as it gets.")
    if not depot_open() or earth["resource_count"] < upgrade_cost():
        return refuse(f"It needs {upgrade_cost()} Iron on Earth.")
    earth["resource_count"] -= upgrade_cost()
    state["depot_level"] += 1
    update_resource_display("Earth")
    return f"The depot now holds {depot_cap()}."


shipment_hooks = []  # fn(world), after each parked load


def _depot_data():
    return {
        "open": depot_open(), "cargo": round(state["depot_cargo"], 1), "cap": depot_cap(), "keep": round(depot_keep() * 100),
        "level": state["depot_level"], "maxed": state["depot_level"] >= DEPOT_MAX_LEVEL, "upgrade": upgrade_cost(),
        "canUpgrade": planet_state["Earth"]["resource_count"] >= upgrade_cost(),
        "worlds": [{"key": w, "name": name_of(w), "resource": PLANETS[w]["resource_name"],
                    "have": math.floor(planet_state[w]["resource_count"] + 1e-9)} for w in open_worlds()],
    }


view("depot", _depot_data, park=_park, draw=_draw, upgrade=_upgrade)
