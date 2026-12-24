"""Material Match -- the shelf: thirty materials with the numbers read from named sources (materials.json, written by
tools/build_materials.py), and the words and units used to show them. A value the sources do not give is simply not
there: the workshop never guesses one, and a brief that asks for it is not met."""

import json
from pathlib import Path

DATA = json.loads((Path(__file__).resolve().parent / "materials.json").read_text(encoding="utf-8"))
READ_DATE = DATA["read"]
SOURCES = DATA["sources"]
ALL = tuple(DATA["materials"])
BY_ID = {m["id"]: m for m in ALL}
IDS = tuple(BY_ID)
TOTAL = len(ALL)

# property id -> (name, unit, short words for "more of it", "less of it")
PROPS = {
    "density": ("Density", "kg/m³", "heavier", "lighter"),
    "stiffness": ("Stiffness", "GPa", "stiffer", "bendier"),
    "strength": ("Strength (pulling)", "MPa", "stronger", "weaker"),
    "crush": ("Strength (crushing)", "MPa", "takes more weight", "takes less weight"),
    "hardness": ("Hardness", "Mohs", "harder", "softer"),
    "heat": ("Melts or softens", "°C", "takes more heat", "takes less heat"),
    "thermal": ("Heat conductivity", "W/m·K", "carries more heat", "carries less heat"),
    "conductivity": ("Electrical conductivity", "MS/m", "conducts better", "conducts less"),
}
PROP_IDS = tuple(PROPS)

PROP_HELP = {
    "density": "How much a cubic metre weighs.",
    "stiffness": "Young's modulus: how hard it is to stretch or bend it a little.",
    "strength": "The pull it takes to break it.",
    "crush": "The squeeze it takes to break it. Listed for only a few materials.",
    "hardness": "The Mohs scale: a harder material scratches a softer one.",
    "heat": "Where it melts, or starts to go soft.",
    "thermal": "How readily heat passes through it. Low numbers insulate.",
    "conductivity": "How readily electricity passes through it, in millions of siemens per metre.",
}

# family id -> (name, shape of its swatch)
FAMILIES = {
    "metal": ("Metal", "hexagon"),
    "stone": ("Stone and glass", "square"),
    "wood": ("Wood and plant", "triangle"),
    "plastic": ("Plastic and rubber", "circle"),
    "cloth": ("Cloth and hide", "diamond"),
    "fibre": ("Strong fibre", "pentagon"),
}
FAMILY_IDS = tuple(FAMILIES)
PRICE_WORDS = ("cheap", "fair", "dear")
PRICE_NOTE = "The price word is Rook Workshop's own shelf tag, made up for the game on %s. It is not a market price." % READ_DATE
TYPICAL_NOTE = "Typical values for teaching and play, not design data."


def value(mid, prop):
    """(low, high) for a material's property, or None when no source gave one."""
    entry = BY_ID[mid]["values"].get(prop)
    return None if entry is None else (entry["lo"], entry["hi"])


def flag(mid, name):
    return name in BY_ID[mid]["flags"]


def number(n):
    if n >= 1000:
        return format(int(round(n)), ",")
    return ("%.4g" % n)


def amount(low, high, prop):
    text = number(low) if low == high else "%s to %s" % (number(low), number(high))
    return "%s %s" % (text, PROPS[prop][1]) if prop != "hardness" else "%s Mohs" % text


def shown(mid, prop):
    """The value as words, or 'not listed'. Metals show their conductivity; listed insulators say so."""
    pair = value(mid, prop)
    if pair is None:
        if prop == "conductivity" and flag(mid, "insulator"):
            return "insulator"
        return "not listed"
    return amount(pair[0], pair[1], prop)


def name(mid):
    return BY_ID[mid]["name"]
