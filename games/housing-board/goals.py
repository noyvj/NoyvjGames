"""Housing Board -- three goals that are always in view, in any order: rounds settled, Common Ground and households housed. Each moves up a step when
it is reached."""

TRACKS = (
    ("settle", "Settle rounds", "Find a plan no one is Concerned about in %d round%s.", "settled", (6, 12, 18, 24, 30)),
    ("common", "Common Ground", "Leave all five Pleased in %d round%s.", "common", (1, 5, 10, 20)),
    ("meet", "Open the Case Book", "House %d different household%s in accepted plans.", "met", (6, 12, 18, 24)),
)


def view(facts):
    out = []
    for gid, label, text, fact, steps in TRACKS:
        value = facts.get(fact, 0)
        need = next((s for s in steps if value < s), steps[-1])
        out.append({"id": gid, "label": label, "description": text % (need, "" if need == 1 else "s"), "have": min(value, need), "need": need, "done": value >= steps[-1]})
    return out
