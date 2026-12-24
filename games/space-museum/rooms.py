"""Space Museum -- every room together, and the jobs each one asks for.

Job ids: `<room>.b` the brief (lights the lamp), `<room>.x` and `<room>.y` the two arrangements, `<room>.l` hanging a sign."""

from rooms_1 import ROOMS as FIRST

ROOMS = FIRST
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
