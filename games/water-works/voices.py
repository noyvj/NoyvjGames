"""Water Works -- what each voice is called, its rule in plain words and its one-line reason. Every rule is shown on screen on request."""

import model

NAMES = {"town": "Townsfolk", "farm": "Farmers", "wild": "Wetland keeper", "down": "Downstream village", "clerk": "Town clerk"}
WORDS = ("Troubled", "Wary", "Content")
MARKS = ("✗", "~", "✓")


def units(n):
    return "%d unit%s" % (n, "" if n == 1 else "s")


def rule(valley, voice):
    if voice == "clerk":
        budget = valley["budget"]
        return ("Content if the works cost %d or less (a tenth of the budget of %d left over), Wary if they cost up to %d, Troubled above that. "
                "The clerk will lend up to %d in all." % (budget - model.spare(budget), budget, budget, model.limit(budget)))
    need = valley["needs"][voice]
    what = {"town": "clean water reaching the homes (river water through the filter works, or well water)",
            "farm": "water on the fields (river water as it is, or well water)",
            "wild": "water running through the marsh, less what the wells draw away",
            "down": "water reaching the village at the end of the river (its old share)"}[voice]
    return "Counts %s. Content with %s or more, Wary with %d or more, Troubled with fewer. Judged in a normal year and in a dry year." % (
        what, units(need), model.near(need))


def reason(valley, voice, plan, entry, year, arrived):
    """One plain line about one year. `arrived` is the water at every node in that year."""
    have = entry["have"] if year == "normal" else entry["dry_have"]
    level = entry[year]
    if voice == "clerk":
        budget = valley["budget"]
        if have > budget:
            return "The works cost %d, which is %d over the budget." % (have, have - budget)
        return "The works cost %d of %d, leaving %d." % (have, budget, budget - have)
    need = valley["needs"][voice]
    if voice == "town":
        if not have:
            if arrived.get("town", 0) and "filter" not in plan["buy"]:
                return "River water reaches the town, but without a filter works none of it is clean to drink."
            return "No clean water reaches the homes."
        if level == model.CONTENT:
            return "%s of clean water reach the homes; we need %d." % (units(have).capitalize(), need)
        return "Only %d of the %d units of clean water we need reach the homes." % (have, need)
    if voice == "farm":
        if level == model.CONTENT:
            return "The fields get %s; they need %d." % (units(have), need)
        return "The fields get only %d of the %d units they need." % (have, need)
    if voice == "wild":
        drawn = model.drawdown(valley, plan["buy"])
        tail = " The wells draw %d of them away." % drawn if drawn else ""
        if level == model.CONTENT:
            return "The marsh keeps %s; it needs %d.%s" % (units(have), need, tail)
        return "The marsh keeps only %d of the %d units it needs.%s" % (have, need, tail)
    if level == model.CONTENT:
        return "%s reach us; our old share is %d." % (units(have).capitalize(), need)
    return "Only %d units reach us; our old share is %d." % (have, need)
