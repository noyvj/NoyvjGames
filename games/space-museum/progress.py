"""Space Museum -- what has been earned: finds, the percentage, and the three goals. All of it is worked out from the jobs done and the signs hung."""

import briefs
import catalogue
import layout
import rooms

LABEL_BONUS = (3, 6, 9, 12)          # hanging this many signs brings one more find each
FINDS_TOTAL = len(catalogue.FIND_IDS)
PERCENT_PARTS = len(rooms.ORDER) * 3 + FINDS_TOTAL


def find_ids(done, signs):
    """The finds held: one for each brief and arrangement done (each has its own), and one for every third sign."""
    out = []
    count = len(rooms.ORDER)
    for n, room_id in enumerate(rooms.ORDER):
        if "%s.b" % room_id in done:
            out.append(catalogue.FIND_IDS[n])
        for k, kind in enumerate(("x", "y")):
            if "%s.%s" % (room_id, kind) in done:
                out.append(catalogue.FIND_IDS[count + 2 * n + k])
    out += [catalogue.FIND_IDS[count * 3 + i] for i, need in enumerate(LABEL_BONUS) if signs >= need]
    return out


def totals(state):
    lit = sum(1 for j in state.done if j.endswith(".b"))
    arranged = sum(1 for j in state.done if not j.endswith(".b"))
    finds = len(state.find_ids())
    return {"rooms": len(rooms.ORDER), "lit": lit, "arrangements": len(rooms.ORDER) * 2, "arranged": arranged, "finds": finds,
            "finds_total": FINDS_TOTAL, "signs": len(state.signs), "percent": (100 * (lit + arranged + finds)) // PERCENT_PARTS,
            "donations": len(state.seen)}


def goals(state, cat):
    """The next three unmet briefs or arrangements (the room you are in first), each with a count."""
    order = [state.room] + [r for r in rooms.ORDER if r != state.room]
    out = []
    for room_id in order:
        room = rooms.BY_ID[room_id]
        placed = layout.placed(state.layout, room_id, cat)
        for kind, (text, clauses, _note) in zip(rooms.KINDS, room["jobs"]):
            job_id = "%s.%s" % (room_id, kind)
            if job_id in state.done:
                continue
            parts = briefs.check(clauses, placed)
            out.append({"id": job_id, "room": room_id, "label": "%s, %s" % (room["name"], rooms.KIND_NAMES[kind].lower()), "description": text,
                        "have": sum(p["have"] for p in parts), "need": sum(p["need"] for p in parts)})
            if len(out) == 3:
                return out
    return out
