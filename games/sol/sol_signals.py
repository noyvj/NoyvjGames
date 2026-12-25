"""R4-PS-25: mystery signals. A world shows odd readings: check three instruments, then name the cause. A right
answer gives that world a small lasting production bonus; a wrong one costs nothing."""

from sol_ft import add_hook, clean_ids, field, refuse, state, view, world_open
from sol_rules import PLANET_DISPLAY_NAMES, PLANETS

BONUS = 1.02
INSTRUMENTS = ("Thermometer", "Seismograph", "Radio")
# cause: (name, one-line meaning, (heat reading, ground reading, radio reading))
CAUSES = {
    "vent": ("Gas vent", "warmth and a steady shake, nothing on the air",
             ("A warm patch.", "A steady tremor.", "Quiet.")),
    "machine": ("Buried machine", "warmth, regular ticking and a repeating call",
                ("A warm patch.", "Regular ticking.", "A repeating pulse.")),
    "storm": ("Weather front", "cooling, a still ground and hiss on the radio",
              ("Cooling fast.", "Nothing moving.", "Crackling static.")),
    "strike": ("Small meteor", "warmth, one thump and hiss on the radio",
               ("A warm patch.", "One sharp thump.", "Crackling static.")),
}
SIGNALS = {"Earth": "machine", "Mars": "storm", "Moon": "strike", "Venus": "vent", "AsteroidBelt": "machine",
           "Pluto": "vent", "JupiterMoons": "storm", "SaturnMoons": "strike"}

field("signals_solved", list, clean_ids(list(SIGNALS)))
add_hook("yield", "Signal solved", lambda planet: BONUS if planet in state["signals_solved"] else 1)

_checked = set()  # "World:index", this visit


def _check(text):
    world, _, index = text.partition(":")
    if world not in SIGNALS or not world_open(world) or index not in ("0", "1", "2"):
        return refuse("That instrument is out of reach.")
    _checked.add(text)
    return f"{INSTRUMENTS[int(index)]}: {CAUSES[SIGNALS[world]][2][int(index)]}"


def _name(text):
    world, _, cause = text.partition(":")
    if world not in SIGNALS or not world_open(world) or cause not in CAUSES or world in state["signals_solved"]:
        return refuse("There is no signal to name there.")
    if not all(f"{world}:{i}" in _checked for i in range(3)):
        return refuse("Check all three instruments first.")
    if cause != SIGNALS[world]:
        return refuse("That does not fit all three readings. Look again.")
    state["signals_solved"].append(world)
    return f"{CAUSES[cause][0]} it is. 2% more {PLANETS[world]['resource_name']} from now on."


def _signal_data():
    return {
        "solved": len(state["signals_solved"]), "total": len(SIGNALS),
        "causes": [{"id": key, "name": name, "hint": hint} for key, (name, hint, _r) in CAUSES.items()],
        "signals": [{
            "world": world, "name": PLANET_DISPLAY_NAMES.get(world, world), "done": world in state["signals_solved"],
            "cause": CAUSES[cause][0] if world in state["signals_solved"] else "",
            "readings": [{"instrument": INSTRUMENTS[i], "text": CAUSES[cause][2][i] if f"{world}:{i}" in _checked else ""}
                         for i in range(3)],
        } for world, cause in SIGNALS.items() if world_open(world)],
    }


view("signals", _signal_data, check=_check, name=_name)
