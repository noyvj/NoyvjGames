"""Food Bank -- the suggestion ladder: a nudge (who is hardest to feed and why), a hint (one box, shown as a ghost) and the answer (the cheapest
Full week the planner found, which "Plan it" puts on the board)."""

import foods
import households
import model

TOP_RUNG = {"easy": 3, "normal": 3, "hard": 2}


def why_hard(week, hid):
    """The plain facts that make this household hard to feed this week."""
    family = model.family_in(week, hid)
    house = households.BY_ID[hid]
    days = len(family["days"])
    out = ["only %d day%s they can be reached" % (days, "" if days == 1 else "s")]
    out += [foods.DIETS[d][0].lower() for d in house["diets"]]
    if not house["cooker"]:
        out.append("no cooker")
    if not house["fridge"]:
        out.append("no fridge")
    if family["wants"]:
        out.append("asking for %s" % " and ".join(foods.WANT_NAMES[w] for w in family["wants"]))
    return out


def hardness(week, hid):
    family = model.family_in(week, hid)
    house = households.BY_ID[hid]
    choices = sum(1 for f in foods.ORDER if not foods.blocked(house, foods.BY_ID[f]))
    needs = sum(family["need"].values()) + 2 * len(family["wants"])
    return needs * 10 - choices * len(family["days"]) // 2


def ranked(week):
    return sorted((f["id"] for f in week["families"]), key=lambda h: (-hardness(week, h), h))


def words(hid, box):
    names = [foods.BY_ID[x]["name"] for x in box["items"]]
    counted = ["%s%s" % (n, " x%d" % names.count(n) if names.count(n) > 1 else "") for n in dict.fromkeys(names)]
    return "%s, %s: %s." % (households.BY_ID[hid]["name"], model.DAYS[box["day"] - 1], ", ".join(counted))


def _same(a, b):
    return bool(a) and a["day"] == b["day"] and sorted(a["items"]) == sorted(b["items"])


def view(week, plan, result, rung, level):
    """What the ladder shows now, and the ghost to draw."""
    out = {"rung": rung, "limit": TOP_RUNG[level], "nudge": "", "hint": "", "answer": [], "ghost": None, "money": ""}
    settled = result["stamp"] == model.PAR
    waiting = [h for h in ranked(week) if result["status"][h] < model.MET]
    if rung >= 1:
        if waiting:
            hid = waiting[0]
            out["nudge"] = "%s are the hardest to feed just now: %s. Try them first." % (households.BY_ID[hid]["name"], ", ".join(why_hard(week, hid)))
        elif settled:
            out["nudge"] = "Everyone is fed and the money is as low as it goes. There is nothing left to suggest."
        else:
            out["nudge"] = "Everyone is fed. It can be done for $%d; you have spent $%d." % (week["par"], result["cost"])
    goal = week["plan"]
    todo = [] if settled else [h for h in ranked(week) if h in goal and not _same(plan.get(h), goal[h])]
    if rung >= 2:
        if todo:
            out["hint"] = "Pack " + words(todo[0], goal[todo[0]])
            out["ghost"] = {"family": todo[0], "day": goal[todo[0]]["day"], "items": list(goal[todo[0]]["items"])}
        else:
            out["hint"] = "These boxes are already as planned. There is nothing to change."
    if rung >= 3:
        out["answer"] = [words(h, goal[h]) for h in ranked(week) if h in goal]
        out["money"] = "This whole week costs $%d." % week["par"]
    return out
