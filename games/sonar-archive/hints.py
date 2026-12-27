"""Sonar Archive -- suggestions, only when asked. A suggestion comes from the same reasoner that proves the charts, in three steps: where to look,
what follows and why, then the move made for you."""

import logic
import waters

LETTERS = "ABCD"


def _steps(chart):
    solver = logic.Solver(chart["n"], chart["shapes"], chart["readings"])
    solver.solve()
    return solver.steps


def _many(number, word):
    return "%d %s%s" % (number, word, "" if number == 1 else "s")


def _why(chart, why, ref, seen):
    n = chart["n"]
    if why in ("near", "ring", "full", "fill"):
        inst, number = chart["readings"][ref]
        name = waters.instrument_name(inst, n)
        head = "The %s reads %d" % (name, number)
        if why == "near":
            return head + ", so no contact lies closer than %s." % _many(number, "step")
        if why == "ring":
            return head + ": something is exactly %s away, and only this square is still open there." % _many(number, "step")
        if why == "full":
            return head + ", and that many are already certain there, so the rest is water."
        return head + ", so every square still open there holds a contact."
    if why in ("must", "beside"):
        sp = chart["contacts"][ref][0]
        who = "contact %s" % LETTERS[ref] + (" (the %s)" % sp["name"] if sp["id"] in seen else "")
        if why == "must":
            return "Every place still left for %s covers it." % who
        return "Wherever %s lies, this square is right beside it, and contacts never touch." % who
    if why == "none":
        return "No contact can reach it from any place still left."
    return "Instruments float in open water."


def suggestion(game):
    """{"look", "say", "move", "cells", "inst"}: `move` is the action the third step carries out."""
    chart, run, n = game.chart, game.run, game.chart["n"]
    solution = chart["solution"]
    wrong = (run["echo"] & ~solution) | (run["water"] & solution)
    if wrong:
        cell = next(logic.bits(wrong))
        return {"look": "One of your marks cannot be right. Look along row %d." % (cell // n + 1),
                "say": "The mark at %s is wrong." % waters.square_name(cell, n),
                "move": {"action": "mark", "cell": cell, "to": "clear"}, "cells": [cell], "inst": None}
    for index, (inst, _number) in enumerate(chart["readings"]):
        if index not in run["sent"]:
            name = waters.instrument_name(inst, n)
            return {"look": "There is an instrument you have not heard yet: the %s." % name,
                    "say": "Send the %s. Sending a marked instrument costs no star." % name,
                    "move": {"action": "send", "inst": index}, "cells": [], "inst": index}
    known = run["echo"] | run["water"] | chart["buoys"]
    steps = _steps(chart)
    at = next((i for i, step in enumerate(steps) if not known >> step[0] & 1), None)
    if at is None:
        cell = next(logic.bits(solution & ~run["echo"]))
        return {"look": "Look at %s." % waters.square_name(cell, n), "say": "%s holds a contact." % waters.square_name(cell, n),
                "move": {"action": "mark", "cell": cell, "to": "echo"}, "cells": [cell], "inst": None}
    cell, value, why, ref = steps[at]
    cells = [c for c, v, w, r in steps[at:] if (v, w, r) == (value, why, ref) and not known >> c & 1]
    seen = game.entries()
    names = ", ".join(waters.square_name(c, n) for c in cells)
    what = ("holds a contact" if len(cells) == 1 else "hold contacts") if value == "echo" else ("is water" if len(cells) == 1 else "are water")
    reason = _why(chart, why, ref, seen)
    if len(cells) > 1:
        reason = reason.replace("covers it.", "covers them.").replace("No contact can reach it", "No contact can reach them")
        reason = reason.replace("this square is right beside it", "these squares are right beside it").replace("only this square is", "only these are")
    inst = ref if why in ("near", "ring", "full", "fill") else None
    if inst is not None:
        look = "Think about the %s." % waters.instrument_name(chart["readings"][inst][0], n)
    elif why in ("must", "beside"):
        look = "Think about where contact %s can still lie." % LETTERS[ref]
    else:
        look = "Think about which squares any contact can still reach."
    return {"look": look, "say": "%s %s. %s" % (names, what, reason), "cells": cells, "inst": inst,
            "move": {"action": "fill", "cells": cells, "to": value}}
