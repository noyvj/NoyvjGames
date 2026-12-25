"""R4-PL: fixed tables and pure rules for the More to do extras (robot crew, strategy catalogue, Circular City). No
browser calls and no state."""

STATIONS = ("repair", "reuse", "recycle")
# R4-PL-1: (id, station, name, quirk, units the station needs before this robot turns up)
ROBOTS = (
    ("tink", "repair", "Tink", "Hums while soldering, always the same four notes.", 1),
    ("patch", "repair", "Patch", "Keeps every spare button, sorted by how sorry it looks.", 3),
    ("screw", "repair", "Mother Screw", "Names each screw and says goodbye to the stripped ones.", 6),
    ("shelley", "reuse", "Shelley", "Labels empty jars 'empty' in very neat letters.", 1),
    ("marlow", "reuse", "Marlow", "Will not stack odd sizes, and stacks them when nobody looks.", 3),
    ("dot", "reuse", "Dot", "Polishes everything twice, the second time for luck.", 6),
    ("crunch", "recycle", "Crunch", "Sorts by colour first and by the rules second.", 1),
    ("magpie", "recycle", "Magpie", "Keeps one shiny thing from each load. Only one. Usually.", 3),
    ("fen", "recycle", "Old Fen", "Sighs at mixed plastic, then separates it anyway.", 6),
)
CYCLES_PER_LEVEL = 3
MAX_LEVEL = 5
MAX_XP = CYCLES_PER_LEVEL * (MAX_LEVEL - 1)


def level_for(xp):
    return min(MAX_LEVEL, 1 + xp // CYCLES_PER_LEVEL)


def _whole(value, top=10**7):
    return isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= top


def clean_store(data):
    """The browser record behind the extras, with anything unexpected replaced by its empty form."""
    data = data if isinstance(data, dict) else {}
    robots = data.get("robots") if isinstance(data.get("robots"), dict) else {}
    crew = data.get("crew") if isinstance(data.get("crew"), dict) else {}
    ids = {r[0]: r[1] for r in ROBOTS}
    return {
        "robots": {k: min(v, MAX_XP) for k, v in robots.items() if k in ids and _whole(v)},
        "crew": {s: k for s, k in crew.items() if s in STATIONS and ids.get(k) == s},
        "credited": data["credited"] if _whole(data.get("credited")) else 1,
    }
