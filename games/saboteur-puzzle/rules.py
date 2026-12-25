"""Saboteur Puzzle -- the rules printed on a case sheet, only the ones that case uses."""

from crew import CREW, FAILURES, SHIFT_NAMES


def lines(case):
    """`case` is a data dict."""
    roles = case.get("roles") or {}

    def name(p):
        return CREW[case["crew"][p]]["name"]

    two = len(case["failures"]) > 1
    out = ["Each of you was in exactly one room%s. A room can hold any number." % ("" if case["shifts"] == 1 else " in each shift"),
           "Crew tell the truth."]
    out.append("%s may say anything, true or not, and was in the failure's room at that time." %
               ("Each saboteur (two different people)" if two else "The saboteur"))
    if roles.get("eng") is not None:
        out.append("Engineer: %s. Tells the truth and is not a saboteur." % name(roles["eng"]))
    if roles.get("joker"):
        out.append("Joker: one of the unnamed crew. Everything the Joker says is untrue. The Joker is not a saboteur.")
    if roles.get("fainter") is not None:
        out.append("Fainter: %s. Not a saboteur. Anything they say that names one particular room (you do not know which) may be wrong."
                   % name(roles["fainter"]))
    if roles.get("pair"):
        a, b = roles["pair"]
        out.append("Pair: %s and %s. If either is a saboteur the other covers, so both may say anything. Otherwise both tell the truth."
                   % (name(a), name(b)))
    if case.get("log"):
        out.append("The door log is always right. A line that is not there tells you nothing.")
    if any(st[1] == "saw" for st in case["statements"]):
        out.append("\"I saw X in the Y\" means both were in the Y at the same time.")
    if any(st[1] in ("shorter", "taller") for st in case["statements"]):
        out.append("Heights are on the crew cards.")
    return out


def failures(case):
    out = []
    for k, (r, s) in enumerate(case["scenes"]):
        fail = FAILURES[case["failures"][k]]
        when = "" if case["shifts"] == 1 else " during the %s shift" % SHIFT_NAMES[case["shifts"]][s]
        out.append({"text": fail[1] + (" It happened%s." % when if when else ""), "verb": fail[2], "short": fail[3]})
    return out
