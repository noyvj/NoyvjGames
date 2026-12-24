"""Query the Archive -- the hint ladder: three free rungs, each opened only when the player asks. 1 Nudge: which table(s). 2 Hint: which clause.
3 Answer: a working query, with a button that puts it in the editor. Filing with the answer still counts."""

import archive

TOP = 3
TOP_RUNG = {"easy": 3, "normal": 3, "hard": 2}   # AN-17: Hard has no answer step


def nudge_text(slip):
    tables = slip["tables"]
    lines = ["%s (%s)" % (t, ", ".join(archive.COLUMNS[t])) for t in tables]
    if len(tables) == 1:
        return "Look in the table %s." % lines[0]
    return "Look in two tables: %s." % " and ".join(lines)


def view(slip, rung, top=TOP):
    """What the hint box shows for this slip with `rung` rungs open."""
    if slip is None:
        return {"shown": False, "rung": 0, "can_ask": False, "can_use": False, "nudge": "", "hint": "", "answer": ""}
    rung = max(0, min(rung, top))
    return {"shown": True, "rung": rung, "can_ask": rung < top, "can_use": rung >= 3,
            "nudge": nudge_text(slip) if rung >= 1 else "",
            "hint": slip["hint"] if rung >= 2 else "",
            "answer": slip["ref"] if rung >= 3 else ""}
