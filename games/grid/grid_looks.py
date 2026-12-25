"""R4-PG-15/21/23 display looks: amber or green phosphor, a neon grid-line look and hand-drawn blueprint plant
pictures. A choice for this device only (prefs "look"); looks.css does the drawing. No number changes."""

from js import document

import grid_runstate as runstate
from grid_deck import btn, notice, panel, para
from grid_prefs import set_pref

LOOKS = (
    ("plain", "Plain"),
    ("amber", "Amber phosphor"),
    ("green", "Green phosphor"),
    ("tron", "Neon grid lines"),
    ("blueprint", "Blueprint pictures"),
)
LOOK_IDS = tuple(look for look, _name in LOOKS)


def current_look():
    look = runstate.prefs.get("look")
    return look if look in LOOK_IDS else "plain"


@notice
def apply_look():
    """No line of its own: keeps the look's class on #game."""
    game = document.getElementById("game")
    for look in LOOK_IDS[1:]:
        if look == current_look():
            game.classList.add(f"look-{look}")
        else:
            game.classList.remove(f"look-{look}")
    return ""


def looks_body():
    out = para("How the control room looks on this device. It overrides the light theme's colours while on and changes "
               "nothing about play.")
    for look, name in LOOKS:
        out += btn("look-pick", name, look, pressed=current_look() == look) + " "
    on = runstate.prefs.get("spark") is not False
    return out + "<br>" + btn("spark-toggle", "Spark the droid: " + ("shown" if on else "hidden"), pressed=on)


def _spark(arg, value):
    set_pref("spark", runstate.prefs.get("spark") is False)


def _pick(arg, value):
    set_pref("look", arg)


panel("looks-panel", "deck-goals", "Looks", looks_body, actions={"look-pick": _pick, "spark-toggle": _spark})
