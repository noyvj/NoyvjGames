"""Salvage Yard -- achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save).

All are read from the facts in the save. None is hidden, none needs luck or speed, every one shows a number and none can be lost."""

import jobs
import logs
import parts

KIND_COUNT = {kind: sum(1 for job in jobs.JOBS if job["kind"] == kind) for kind in parts.KINDS}

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_light", "First Light", "Restore your first machine.", "shelf", 1),
    ("full_row", "A Full Row", "Put ten machines on the shelf.", "shelf", 10),
    ("full_shelf", "Full Shelf", "Restore all thirty machines.", "shelf", jobs.TOTAL),
    ("robot_friends", "Robot Friends", "Restore every robot.", "robot", KIND_COUNT["robot"]),
    ("on_air", "On Air", "Restore every radio.", "radio", KIND_COUNT["radio"]),
    ("far_callers", "Far Callers", "Restore every probe.", "probe", KIND_COUNT["probe"]),
    ("lights_on", "Lights On", "Restore every lamp.", "lamp", KIND_COUNT["lamp"]),
    ("clean_bench", "Clean Bench", "Earn a Tidy star: restore a machine with no refused move.", "tidy", 1),
    ("steady_mender", "Steady Mender", "Earn ten Tidy stars.", "tidy", 10),
    ("own_two_hands", "Own Two Hands", "Restore ten machines without asking for a suggestion.", "unaided", 10),
    ("quiet_reader", "Quiet Reader", "Collect ten owner logs.", "logs", 10),
    ("every_voice", "Every Voice", "Collect every owner log.", "logs", logs.TOTAL),
    ("parts_drawer", "Parts Drawer", "Record every part in the Parts Catalogue.", "parts", parts.TOTAL_PARTS),
    ("odd_one", "The Odd One", "Restore an Odd Lot.", "odd", 1),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL = len(ACHIEVEMENTS)


def facts(shelf, odd_count, seen_parts):
    """`shelf` is {job id: {"tidy", "unaided"}}; `seen_parts` is a set of "kind:part" keys."""
    known = [jid for jid in shelf if jid in jobs.BY_ID]
    out = {"shelf": len(known), "tidy": sum(1 for j in known if shelf[j].get("tidy")), "unaided": sum(1 for j in known if shelf[j].get("unaided")),
           "logs": sum(1 for j in known if j in logs.LOGS), "parts": len(seen_parts), "odd": odd_count}
    for kind in parts.KINDS:
        out[kind] = sum(1 for j in known if jobs.BY_ID[j]["kind"] == kind)
    return out


def earned(values):
    """The ids earned right now, in manifest order."""
    return [i for i, _l, _d, fact, need in ACHIEVEMENTS if values.get(fact, 0) >= need]


def view(values):
    out = []
    for i, label, description, fact, need in ACHIEVEMENTS:
        have = min(values.get(fact, 0), need)
        out.append({"id": i, "label": label, "description": description, "earned": have >= need, "have": have, "need": need})
    return out


def next_goals(values, count=3):
    return [a for a in view(values) if not a["earned"]][:count]


def summary(values):
    n = len(earned(values))
    return {"earned": n, "total": TOTAL, "text": "%d of %d achievements earned" % (n, TOTAL)}
