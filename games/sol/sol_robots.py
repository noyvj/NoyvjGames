"""R4-PS-4: a quiet maintenance robot on every world. Each keeps a short log that fills in as you play, and each made
one mistake early on that it never quite lives down."""

import sol_runstate as runstate
from sol_ft import campaign_only, field, state, tick_hooks, view
from sol_rules import PLANETS, planet_state
from sol_why import name_of

ROBOTS = {  # world: (name, first entry, the callback it keeps making)
    "Earth": ("Pell", "Booted. Labelled the Recycler as a miner and ran it backwards until lunch. Earth was briefly dirtier. Sorry.",
              "The Recycler is the right way round. I check. I will always check."),
    "Mars": ("Ock", "Booted. Welded my own charging door shut from the inside of the schedule. Charged through the vent for a week.",
             "The charging door opens. I have not welded anything today that opens."),
    "Moon": ("Dunn", "Booted. Raked the landing pad smooth and removed the landing marks. A supply ship circled twice, politely.",
             "The pad is still marked. I painted the marks three times. It may be too many marks."),
    "Venus": ("Vee", "Booted. Opened the window to let the heat out. There is more heat outside. That was the lesson.",
              "All windows are shut. I have written SHUT on each one, facing me."),
    "AsteroidBelt": ("Burr", "Booted. Threw a spare bolt to see how far it would go. It has not come back. It was the only one.",
                     "I did not throw anything. The bolt is still out there, being a bolt."),
    "Pluto": ("Ysolde", "Booted. Reported sunrise as a fault. Raised it again the next day, with more urgency.",
              "Sunrise happened. I did not report it. I wanted to."),
    "JupiterMoons": ("Ferro", "Booted. Said good morning to a storm for eleven days before checking whether it was a colleague.",
                     "The storm is not a colleague. It still has not said anything back."),
    "SaturnMoons": ("Juniper", "Booted. Filled the tea urn with methane, because the label said LIQUID. Nobody drank it. Barely.",
                    "The urn has water in it. I read the whole label now, including the small part."),
}
# (key, line before the callback, test on the world's state)
MOMENTS = [
    ("arrive", "", lambda s: True),
    ("gen", "First machine running. It hums, a bit flat.", lambda s: s["generator_count"] >= 1),
    ("rec", "First Recycler up. The air agrees, slowly.", lambda s: s["recycler_count"] >= 1),
    ("many", "Ten machines. I have named none of them. That is a discipline.", lambda s: s["generator_count"] >= 10),
    ("low", "Ecology is poor. I have stopped saying it is fine.", lambda s: s["ecology_health"] < 25),
    ("route", "A shipment left. I waved. It does not have windows.", lambda s: bool(s["trade_routes"])),
    ("quarter", "Terraforming a quarter done. Something green, or a very optimistic stain.", lambda s: s["terraform_progress"] >= 25),
    ("half", "Halfway. I was not sure we did halves here.", lambda s: s["terraform_progress"] >= 50),
    ("full", "Finished. I will keep sweeping. Someone has to.", lambda s: s["terraform_progress"] >= 100),
]
MOMENT_KEYS = [m[0] for m in MOMENTS]
ENTRY_IDS = [f"{world}:{key}" for world in ROBOTS for key in MOMENT_KEYS]


def _clean(value):
    return [v for i, v in enumerate(value) if v in ENTRY_IDS and v not in value[:i]] if isinstance(value, list) else None


field("robot_log", list, _clean)


@campaign_only
def check_robots():
    seen = set(state["robot_log"])
    for world in ROBOTS:
        if world not in runstate.visited_bodies:
            continue
        for key, _line, met in MOMENTS:
            if f"{world}:{key}" not in seen and met(planet_state[world]):
                state["robot_log"].append(f"{world}:{key}")


tick_hooks.append(check_robots)


def entry_text(entry_id):
    world, _, key = entry_id.partition(":")
    _name, first, callback = ROBOTS[world]
    if key == "arrive":
        return first
    line = MOMENTS[MOMENT_KEYS.index(key)][1]
    return f"{line} {callback}" if key in ("gen", "low", "half", "full") else line


def _robot_data():
    check_robots()
    return {"robots": [{
        "world": name_of(world), "name": ROBOTS[world][0],
        "log": [entry_text(e) for e in state["robot_log"] if e.startswith(world + ":")],
    } for world in PLANETS if any(e.startswith(world + ":") for e in state["robot_log"])], "total": len(ENTRY_IDS),
        "found": len(state["robot_log"])}


view("robots", _robot_data)
