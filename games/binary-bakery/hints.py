"""Binary Bakery -- the hint ladder of a slip: a nudge (one tray that belongs), a hint (which of the bigger trays go on, also shown as ghost marks) and the
answer (every row, with a button that sets it). Free, only on request, and worked out from the switches as they are now."""

import bits
import solver

RUNGS = 3
TOP_RUNG = {"easy": 3, "normal": 3, "hard": 2}   # AN-17: Hard has no answer step


def _half(n):
    """How many of a row's biggest trays the hint speaks about."""
    return (n + 1) // 2


def _movable_rows(order):
    return [(r, row) for r, row in enumerate(order["rows"]) if row["fixed"] is None]


def _named(order, row, text):
    return "%s: %s" % (row["label"], text) if len(order["rows"]) > 1 else text


def nudge_text(order, answer):
    for r, row in _movable_rows(order):
        for i, size in sorted(enumerate(row["trays"]), key=lambda item: -item[1]):
            if answer[r][i] and i not in row["stuck"]:
                made = bits.value(row["trays"], answer[r])
                lead = ""
                if order["kind"] == "add":
                    lead = "The drawer holds %d, so your row needs %d. " % (order["have"], made)
                return lead + _named(order, row, "the %d tray belongs in it." % size)
    return "Leave the switches that can move switched off."


def ghosts(order, answer):
    """{row: [switch indexes]}: the bigger trays of each movable row that are on in the answer."""
    out = {}
    for r, row in _movable_rows(order):
        out[r] = [i for i in range(_half(len(row["trays"]))) if answer[r][i] and i not in row["stuck"]]
    return out


def hint_text(order, answer):
    marks = ghosts(order, answer)
    lines = []
    for r, row in _movable_rows(order):
        looked = ", ".join(str(size) for size in row["trays"][:_half(len(row["trays"]))])
        chosen = [str(row["trays"][i]) for i in marks[r]]
        lines.append(_named(order, row, "of the trays %s, turn on %s." % (looked, ", ".join(chosen) if chosen else "none")))
    return " ".join(lines)


def answer_text(order, answer):
    return " ".join(_named(order, row, "%s." % bits.words(row["trays"], answer[r])) for r, row in _movable_rows(order))


def view(order, settings, rung, done, top=RUNGS):
    """What the hint box shows. `rung` is how many steps have been opened for this slip."""
    rung = min(rung, top)
    out = {"rung": rung, "max": top, "can_ask": rung < top and not done, "shown": rung > 0 and not done, "nudge": "", "hint": "", "answer": "",
           "ghosts": {}}
    if rung and not done:
        answer = solver.nearest(order, settings)
        out["nudge"] = nudge_text(order, answer)
        if rung >= 2:
            out["hint"] = hint_text(order, answer)
            out["ghosts"] = {str(r): [i for i in marks if not settings[r][i]] for r, marks in ghosts(order, answer).items()}
        if rung >= 3:
            out["answer"] = answer_text(order, answer)
    return out
