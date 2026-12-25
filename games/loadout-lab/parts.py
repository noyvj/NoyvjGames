"""Loadout Lab -- the 24 parts and the pair bonuses. All invented. (The bench conditions are in rigs.py.)

A build is four part numbers: one Core, one Drive, one Frame and one Tool (0 to 5 in each slot). Its code is those four digits, for example "0143".
The codes are written into saves: never reorder, remove or renumber a part."""

STATS = ("power", "haul", "speed", "heat", "mass")
STAT_NAMES = {"power": "Power", "haul": "Haul", "speed": "Speed", "heat": "Heat", "mass": "Mass"}
SLOTS = ("core", "drive", "frame", "tool")
SLOT_NAMES = {"core": "Core", "drive": "Drive", "frame": "Frame", "tool": "Tool"}
PER_SLOT = 6
HEAT_LIMIT = 20
EMPTY = "-"


def _part(pid, name, tags, power=0, haul=0, speed=0, heat=0, mass=0, convert=None, note=""):
    return {"id": pid, "name": name, "tags": tags, "convert": convert, "note": note,
            "stats": {"power": power, "haul": haul, "speed": speed, "heat": heat, "mass": mass}}


# A conversion is (from stat, to stat, top, bottom): the "to" stat gains the "from" stat times top over bottom, rounded down.
PARTS = {
    "core": (
        _part("ember", "Ember Cell", ("steam",), power=10, heat=6, mass=3),
        _part("ion_core", "Ion Core", ("ion",), power=8, speed=2, heat=4, mass=2),
        _part("leaf", "Solar Leaf", ("solar", "light"), power=5, speed=3, mass=1),
        _part("coil", "Coil Heart", ("magnet",), power=7, haul=2, heat=2, mass=3),
        _part("frost", "Frost Cell", ("cool",), power=4, heat=-4, mass=2),
        _part("pile", "Dense Pile", ("heavy",), power=14, heat=10, mass=8),
    ),
    "drive": (
        _part("jet", "Ion Jet", ("ion",), power=2, speed=10, heat=5, mass=2),
        _part("tread", "Tread Set", ("cargo", "heavy"), haul=8, speed=4, mass=6),
        _part("legs", "Spring Legs", ("spring", "light"), speed=8, mass=2),
        _part("piston", "Steam Piston", ("steam",), power=3, haul=5, speed=5, heat=7, mass=5),
        _part("maglev", "Maglev Skid", ("magnet",), haul=3, speed=7, heat=1, mass=3),
        _part("wheels", "Soft Wheels", ("light",), haul=3, speed=6, mass=3),
    ),
    "frame": (
        _part("reed", "Reed Frame", ("light",), haul=2, speed=3, mass=1),
        _part("cage", "Cargo Cage", ("cargo",), haul=12, speed=-2, mass=7),
        _part("fins", "Finned Shell", ("cool",), haul=3, heat=-5, mass=3),
        _part("plate", "Plate Hull", ("heavy",), power=2, haul=6, mass=9),
        _part("sail", "Sail Frame", ("solar",), power=4, haul=1, speed=2, mass=2),
        _part("springs", "Spring Chassis", ("spring",), haul=4, speed=4, mass=3),
    ),
    "tool": (
        _part("arm", "Grab Arm", ("cargo",), power=-1, haul=6, mass=2),
        _part("fan", "Fan Vane", ("cool",), speed=1, heat=-6, mass=1),
        _part("winch", "Winch", ("magnet",), speed=-1, mass=4, convert=("mass", "haul", 1, 1),
              note="Adds the build's Mass to Haul."),
        _part("flywheel", "Flywheel", ("spring",), heat=1, mass=3, convert=("mass", "power", 1, 2),
              note="Adds half the build's Mass to Power."),
        _part("tap", "Boiler Tap", ("steam",), heat=2, mass=2, convert=("heat", "speed", 1, 2),
              note="Adds half the build's Heat to Speed."),
        _part("dynamo", "Dynamo", ("ion",), mass=3, convert=("speed", "power", 1, 2),
              note="Adds half the build's Speed to Power."),
    ),
}

# Pair bonuses, keyed by a tag shared by two or more parts in the build. `times` multiplies (top, bottom, rounded down); `plus` adds. A tag with
# `trio` uses the bigger bonus instead when three or more parts carry it.
PAIRS = (
    {"tag": "ion", "name": "Ion pair", "times": {"power": (3, 2)}, "trio": {"power": (2, 1)}},
    {"tag": "steam", "name": "Steam pair", "times": {"power": (3, 2)}, "plus": {"heat": 3}},
    {"tag": "cargo", "name": "Cargo pair", "times": {"haul": (5, 4)}, "trio": {"haul": (2, 1)}},
    {"tag": "magnet", "name": "Magnet pair", "times": {"haul": (5, 4), "speed": (5, 4)}},
    {"tag": "spring", "name": "Spring pair", "times": {"speed": (3, 2)}, "trio": {"speed": (2, 1)}},
    {"tag": "cool", "name": "Cool pair", "plus": {"heat": -4}},
    {"tag": "solar", "name": "Sun pair", "times": {"power": (2, 1)}},
    {"tag": "light", "name": "Light pair", "times": {"speed": (5, 4)}, "trio": {"speed": (3, 2)}},
    {"tag": "heavy", "name": "Heavy pair", "times": {"haul": (5, 4), "power": (5, 4)}},
)


def parts_of(code):
    """The parts of a build code, in slot order. An empty slot ("-") is left out."""
    return [PARTS[slot][int(ch)] for slot, ch in zip(SLOTS, code) if ch != EMPTY]


def valid_code(code, partial=False):
    allowed = "012345" + (EMPTY if partial else "")
    return isinstance(code, str) and len(code) == len(SLOTS) and all(ch in allowed for ch in code)


def all_codes():
    return ["%d%d%d%d" % (a, b, c, d) for a in range(PER_SLOT) for b in range(PER_SLOT) for c in range(PER_SLOT) for d in range(PER_SLOT)]


def build_name(code):
    return ", ".join(p["name"] for p in parts_of(code))


BY_PART_ID = {p["id"]: (slot, n) for slot in SLOTS for n, p in enumerate(PARTS[slot])}
