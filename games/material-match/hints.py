"""Material Match -- the hint ladder for one brief: a suggestion, then the shelf greyed by the first limit, then a pick
that works. Each rung is asked for; nothing is shown on its own and nothing costs anything."""

import check
import materials
import rules

RUNGS = 3
TOP_RUNG = {"easy": 3, "normal": 3, "hard": 2}   # AN-17: the highest rung the ladder opens at each difficulty (Hard has no answer step)
LABELS = ("Nudge", "Hint", "Answer")


def active_part(brief, pid):
    return next((p for p in brief["parts"] if p["id"] == pid), brief["parts"][0])


def greyed(brief, pid, level):
    """Materials to grey out on the shelf: at rung two or more, those missing the first limit of the part being picked."""
    if level < 2:
        return ()
    rule = active_part(brief, pid)["need"][0]
    return tuple(m for m in materials.IDS if not rules.passes(m, rule))


def answer_words(brief):
    return ", ".join("%s on the %s" % (materials.name(brief["answer"][p["id"]]), p["name"].lower()) for p in brief["parts"])


def shown(brief, pid, level):
    """The rungs already asked for, as sentences."""
    out = []
    if level >= 1:
        out.append(brief["nudge"])
    if level >= 2:
        part = active_part(brief, pid)
        first = rules.words(part["need"][0])
        left = len(check.candidates({"need": part["need"][:1]}))
        out.append("For the %s, start with \"%s\": %d of %d materials meet it, and the rest are greyed out on the shelf."
                   % (part["name"].lower(), first[0].lower() + first[1:], left, materials.TOTAL))
    if level >= 3:
        out.append("This works: %s." % answer_words(brief))
    return [{"label": LABELS[i], "text": text} for i, text in enumerate(out)]
