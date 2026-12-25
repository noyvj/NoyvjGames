"""Lexis -- contact settings (R4-PX-30): how many example transmissions planets 1 to 3 send, and whether spare
signs sit among the ones you build with. Standard is the game as it has always been. Every setting is checked to
stay deducible (tests/test_levels.py).
"""

from functools import lru_cache

from bridge import Stock, react as react_bridge
from bridge_scenes import BridgeScene, bridge_scenes
from compound import Tray, react as react_compound
from compound_scenes import CompoundScene, compound_scenes
from pulse import PULSE, say_lamps
from scenes import Scene, pulse_scenes
from world import react as react_pulse

SETTINGS = ("gentle", "standard", "sharp")

# Gentle sends these after the usual ones. None of them shows what a world goes on to ask for.
EXTRAS = {"pulse": (("lamp-3", say_lamps(3)), ("lamp-4", say_lamps(4))),
          "compound": (("ko-again", "ko"), ("mo-again", "mo")),
          "bridge": (("to-p-2", "to p 0010"), ("ko-q", "ko q"))}

# Sharp sends only these, which are still enough to work everything out.
SHARP = {"pulse": ("lamp-1", "lamp-2", "door-open", "door-shut"), "compound": ("ko", "mu", "to"),
         "bridge": ("mo-p-2", "ku-n", "mo-q")}

# Spare signs in Sharp: no transmission ever carries them and no world reads them.
DECOYS = {"x": "M5 6 C10 2 14 10 19 6 M5 18 C10 14 14 22 19 18", "r": "M5 5 L12 19 L19 5 M9 11 L15 11"}

_STANDARD = {"pulse": pulse_scenes(), "compound": compound_scenes(), "bridge": bridge_scenes()}


def _extended(planet):
    """The standard scenes followed by the gentle extras, each starting where the one before ended."""
    out = list(_STANDARD[planet])
    now = out[-1].after
    for scene_id, message in EXTRAS[planet]:
        if planet == "pulse":
            after = react_pulse(message, now, PULSE).station
            out.append(Scene(scene_id, message, now, after))
        elif planet == "compound":
            after = react_compound(message, Tray(now.items)).tray
            out.append(CompoundScene(scene_id, message, now, after))
        else:
            reaction = react_bridge(message, Stock(now.items))
            after = reaction.stock
            out.append(BridgeScene(scene_id, message, now, after, reaction.reply))
        now = after
    return tuple(out)


@lru_cache(maxsize=None)
def scenes(planet, setting="standard"):
    if setting == "gentle":
        return _extended(planet)
    if setting == "sharp":
        return tuple(s for s in _STANDARD[planet] if s.id in SHARP[planet])
    return _STANDARD[planet]


def longest(planet):
    return len(scenes(planet, "gentle"))


def heard_all(state):
    """Every transmission of planets 1 and 2 received, at the setting in play (the Patient Listener mark)."""
    setting = getattr(state, "setting", "standard")
    return (state.scenes_seen >= len(scenes("pulse", setting))
            and state.compound_scenes_seen >= len(scenes("compound", setting)))


def decoys(planet, setting):
    """The spare signs offered in the composer of a planet."""
    if setting != "sharp":
        return []
    return {"compound": ["x"], "bridge": ["r"]}.get(planet, [])
