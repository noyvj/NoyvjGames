"""R4-PS-2: a catalogue of forty named sights, five for every world, each opened by something you do there. The fact
on each card is read live from NASA's image library by the page (ft-wonders.js)."""

import sol_runstate as runstate
from sol_ft import campaign_only, clean_ids, field, state, tick_hooks, view
from sol_rules import planet_state
from sol_why import name_of

# The five ways in, the same on every world: (key, words, test on the world's state and whether you have been).
WAYS = [
    ("visit", "Visit", lambda s, been: been),
    ("gen", "Own 5 generators", lambda s, been: s["generator_count"] >= 5),
    ("rec", "Own 3 Recyclers", lambda s, been: s["recycler_count"] >= 3),
    ("half", "Terraform to 50%", lambda s, been: s["terraform_progress"] >= 50),
    ("full", "Terraform to 100%", lambda s, been: s["terraform_progress"] >= 100),
]
SIGHTS = {  # world: five sights, in the order of WAYS
    "Earth": ["Grand Canyon", "Himalayas", "Great Barrier Reef", "Aurora Borealis", "Sahara Desert"],
    "Mars": ["Olympus Mons", "Valles Marineris", "Gale Crater", "Jezero Crater", "Mars polar ice cap"],
    "Moon": ["Sea of Tranquility", "Tycho crater", "Copernicus crater", "Apollo 11 landing site", "Lunar south pole"],
    "Venus": ["Venus clouds", "Maxwell Montes", "Maat Mons", "Aphrodite Terra", "Artemis Corona Venus"],
    "AsteroidBelt": ["Ceres Occator crater", "Vesta", "Psyche asteroid", "Gaspra asteroid", "Ida and Dactyl"],
    "Pluto": ["Sputnik Planitia", "Charon", "Pluto mountains", "Pluto haze", "Arrokoth"],
    "JupiterMoons": ["Great Red Spot", "Europa ice", "Io volcano", "Ganymede", "Callisto"],
    "SaturnMoons": ["Saturn rings", "Titan lakes", "Enceladus plumes", "Iapetus", "Saturn hexagon"],
}
ALL_SIGHTS = [name for names in SIGHTS.values() for name in names]

field("wonders", list, clean_ids(ALL_SIGHTS))


@campaign_only
def check_wonders():
    """Opens every sight whose deed is done. Kept for good: a reset or prestige never takes one back."""
    for world, names in SIGHTS.items():
        been = world in runstate.visited_bodies
        for name, (_key, _words, met) in zip(names, WAYS):
            if name not in state["wonders"] and met(planet_state[world], been):
                state["wonders"].append(name)


tick_hooks.append(check_wonders)


def _wonder_data():
    check_wonders()
    found = state["wonders"]
    return {
        "found": len(found), "total": len(ALL_SIGHTS), "percent": len(found) * 100 // len(ALL_SIGHTS),
        "worlds": [{"key": world, "name": name_of(world),
                    "sights": [{"name": name, "open": name in found, "how": WAYS[i][1]} for i, name in enumerate(names)]}
                   for world, names in SIGHTS.items()],
    }


view("wonders", _wonder_data)
