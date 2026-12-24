"""Repair the Ship's Code: the Bug Bestiary, twelve kinds of bug. A kind is met when a level that has it is fixed; each has three."""

KINDS = (
    ("operator", "Wrong operator", "A sign or symbol that does a different job from the one wanted, such as + for -."),
    ("variable", "Wrong variable", "The right sum with the wrong name in it: two similar values got swapped."),
    ("order", "Wrong order", "The right pieces done in the wrong order, from brackets to whole lines."),
    ("division", "Wrong division", "A fraction kept when a whole number was wanted, or the other way round: / and //."),
    ("missing_return", "Missing return", "The answer is worked out and never handed back, so the function gives None."),
    ("constant", "Wrong constant", "A fixed number, position or key that is simply not the right one."),
    ("comparison", "Wrong comparison", "A test that points the wrong way, leaves out the edge or compares the wrong thing."),
    ("logic", "Mixed-up logic", "and, or and not joined so the rule lets through what it should stop."),
    ("edge", "Forgotten edge case", "A rare value, such as zero or nothing at all, that needs a rule of its own."),
    ("off_by_one", "Off by one", "Counting one too many or one too few, usually at the start or the end."),
    ("start", "Wrong starting value", "A counter or best value that begins with the wrong thing already in it."),
    ("indent", "Indented wrong", "A line inside the loop or branch that should be outside it, or the reverse."),
)
IDS = tuple(k[0] for k in KINDS)
NAMES = {k[0]: k[1] for k in KINDS}


def met(fixed, by_id):
    """{kind: number of levels of that kind fixed}."""
    out = {}
    for lid in fixed:
        kind = by_id[lid]["bug"]
        out[kind] = out.get(kind, 0) + 1
    return out


def view(fixed, by_id):
    counts = met(fixed, by_id)
    out = []
    for kind, name, words in KINDS:
        examples = [by_id[lid]["title"] for lid in fixed if by_id[lid]["bug"] == kind]
        have = counts.get(kind, 0)
        total = sum(1 for lv in by_id.values() if lv["bug"] == kind)
        out.append({"id": kind, "name": name if have else "Not met yet", "words": words if have else "Fix a system with this kind of bug to fill the page.",
                    "met": bool(have), "have": have, "total": total, "examples": examples})
    return out
