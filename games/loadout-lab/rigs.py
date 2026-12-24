"""Loadout Lab -- the bench conditions. One per challenge, always shown in words. All invented.

`every` changes each build once; `tags` is a list of (tags, changes), applied once for each part that carries one of the tags; `ramp` takes half of
Mass off Speed. The line is built from these numbers, so the words cannot drift from the rules."""

from parts import STAT_NAMES, STATS


def _rig(name, *tags, **other):
    return dict({"name": name, "tags": tags}, **other)


def _t(words, **changes):
    return (tuple(words.split()), changes)


RIGS = {
    "plain": _rig("Plain bench"),
    "cold": _rig("Cold room", every={"heat": -6}),
    "warm": _rig("Warm room", every={"heat": 5}),
    "ramp": _rig("Steep ramp", ramp=True),
    "charged": _rig("Charged floor", _t("ion magnet", power=3)),
    "windy": _rig("Wind tunnel", _t("light solar", speed=3)),
    "yard": _rig("Loading yard", _t("heavy cargo", haul=4)),
    "door": _rig("Narrow door", _t("cargo", haul=-7)),
    "shade": _rig("Shaded hall", _t("solar", power=-5), _t("steam", power=4)),
    "static": _rig("Static floor", _t("ion", power=-4, speed=-4), _t("spring", speed=6)),
    "mud": _rig("Mud pit", _t("light", speed=-4), _t("heavy", speed=5, haul=4)),
    "deck": _rig("Steel deck", _t("magnet", haul=9, speed=4)),
    "sunroom": _rig("Sun room", _t("solar", power=9, haul=6)),
    "mist": _rig("Ion mist", _t("ion", speed=7, haul=5)),
    "sprung": _rig("Sprung floor", _t("spring", speed=6, haul=8)),
    "ice": _rig("Ice bay", _t("cool", power=8, haul=12, speed=8)),
    "boiler": _rig("Boiler house", _t("steam", power=6, haul=9, speed=6)),
    "feather": _rig("Feather bench", _t("light", power=5, haul=10)),
    "forge": _rig("Forge floor", _t("heavy", power=8, speed=8)),
    "depot": _rig("Depot", _t("cargo", power=7, speed=7)),
    "rust": _rig("Rust corner", _t("magnet", haul=-4), _t("cool", speed=8)),
    "damper": _rig("Ion damper", _t("ion", power=-9), _t("cargo", power=5)),
    "crates": _rig("Crate tax", _t("cargo", haul=-5), _t("steam", haul=9)),
    "overcast": _rig("Overcast skylight", _t("solar", power=-7), _t("light", power=9)),
    "draught": _rig("Dry draught", _t("cool", power=-7), _t("spring", power=9)),
    "headwind": _rig("Headwind", _t("light", speed=-9), _t("cool", speed=9)),
    "slack": _rig("Loose springs", _t("spring", speed=-7), _t("magnet", speed=5)),
    "soft": _rig("Soft floor", _t("heavy", haul=-9), _t("cargo", haul=9)),
    "gale": _rig("Side gale", _t("light", speed=-7), _t("spring", speed=5)),
    "thin": _rig("Thin ice", _t("heavy", haul=-7), _t("ion", haul=9)),
    "dim": _rig("Dim lab", _t("light", power=-9), _t("spring", power=9)),
    "hum": _rig("Humming wall", _t("light", power=-5), _t("ion", power=5)),
    "cable": _rig("Slack cables", _t("spring", speed=-9), _t("cargo", speed=9)),
    "night": _rig("Night shift", _t("solar", power=-9), _t("magnet", power=9)),
}


def _changes(changes):
    return ", ".join("%s %+d" % (STAT_NAMES[s], changes[s]) for s in STATS if changes.get(s))


def line(rig):
    """The bench condition in words."""
    bench = RIGS[rig]
    out = []
    if "every" in bench:
        out.append("Every build gets %s." % _changes(bench["every"]))
    if bench.get("ramp"):
        out.append("Speed drops by half of Mass.")
    for tags, changes in bench["tags"]:
        out.append("Each %s part gets %s." % (" or ".join(tags), _changes(changes)))
    return " ".join(out) or "No special conditions."
