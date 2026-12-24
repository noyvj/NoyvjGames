"""Repair the Ship's Code: the hint ladder. Nudge (which line), Hint (the kind of bug), Answer (the change, with an Apply button). Asked for only, free,
and a system fixed with help still counts as fixed."""

import bestiary

ASK = "Would you like a suggestion?"


def _lines(lv):
    return sorted(lv["edits"])


def nudge(lv):
    numbers = _lines(lv)
    words = "Look at line %d" % numbers[0] if len(numbers) == 1 else "Look at lines %d and %d" % (numbers[0], numbers[-1])
    return words + " of the code you were given."


def hint(lv):
    return "%s: %s" % (bestiary.NAMES[lv["bug"]], lv["hint"])


def answer(lv):
    """The change, line by line: what the given code says and what it should say ("" for a line to delete)."""
    given = lv["code"].split("\n")
    return [{"line": n, "old": given[n - 1], "new": lv["edits"][n] or ""} for n in _lines(lv)]


TOP_RUNG = {"easy": 3, "normal": 3, "hard": 2}   # AN-17: Hard has no answer step


def view(lv, rung, fixed_code, top=3):
    rung = min(rung, top)
    return {"rung": rung, "ask": ASK, "can_ask": rung < top, "button": ASK if rung == 0 else ("Show the hint" if rung == 1 else "Show the answer"),
            "nudge": nudge(lv) if rung >= 1 else "", "hint": hint(lv) if rung >= 2 else "", "answer": answer(lv) if rung >= 3 else [],
            "can_apply": rung >= 3 and not fixed_code}
