"""Space Museum -- every room together, and the jobs each one asks for.

Job ids: `<room>.b` the brief (lights the lamp), `<room>.x` and `<room>.y` the two arrangements, `<room>.l` hanging a sign."""

from rooms_1 import ROOMS as FIRST
from rooms_2 import ROOMS as SECOND
from rooms_3 import ROOMS as THIRD

ROOMS = FIRST + SECOND + THIRD
BY_ID = {r["id"]: r for r in ROOMS}
ORDER = tuple(r["id"] for r in ROOMS)
KINDS = ("b", "x", "y")
KIND_NAMES = {"b": "Brief", "x": "Arrangement one", "y": "Arrangement two"}
SLOT_NAMES = {"p": "Plinth", "w": "Wall hook", "c": "Case", "s": "Shelf space"}


def jobs():
    """Every brief and arrangement in room order as (job id, room, kind, text, clauses, note)."""
    for room in ROOMS:
        for kind, (text, clauses, note) in zip(KINDS, room["jobs"]):
            yield "%s.%s" % (room["id"], kind), room, kind, text, clauses, note


JOBS = {j[0]: j for j in jobs()}


def slot_names(room):
    """["Plinth 1", "Plinth 2", ..., "Wall hook 1"] for a room's slots."""
    seen, out = {}, []
    for kind in room["slots"]:
        seen[kind] = seen.get(kind, 0) + 1
        out.append("%s %d" % (SLOT_NAMES[kind], seen[kind]))
    return out


# A room's sign: two words from short lists. A case can also carry one card word. Both are only names; they never change a brief.
SIGN_FIRST = ("Quiet", "Long", "Small", "Late", "Lower", "Borrowed", "Odd", "Kept")
SIGN_SECOND = ("Corner", "Gallery", "Shelf", "Drawer", "Watch", "Harbour", "Collection", "Room")
CARD_WORDS = ("Found", "Kept", "Mended", "Lent", "Tired", "Loved", "Spare", "Last")
LOOKS = ("Dusk", "Harbour", "Ember", "Night")           # room colours, offered once a lamp is lit
CASE_SLOTS = tuple((r["id"], str(n + 1)) for r in ROOMS for n, k in enumerate(r["slots"]) if k == "c")
