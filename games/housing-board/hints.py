"""Housing Board -- the suggestion ladder: a nudge (the household with the fewest suitable homes), a hint (one placement, shown as a ghost) and the
answer (a whole plan the board would accept). Free and only on request. Nothing is remembered but how many steps are open."""

import rules
from voices import NAMES

TOP_RUNG = {"easy": 3, "normal": 3, "hard": 2}


def _suits(round_, household):
    return [h for h in round_["homes"] if rules.can_take(h, household)]


def _tightest(round_, plan):
    """The household of the target plan, not yet placed there, with the fewest suitable homes."""
    best = round_["best"]
    where = {who: home for home, who in best.items()}
    waiting = [h for h in round_["households"] if h["id"] in where and plan.get(where[h["id"]]) != h["id"]]
    if not waiting:
        return None, where
    return min(waiting, key=lambda h: (len(_suits(round_, h)), -h["need"], round_["households"].index(h))), where


def _helps(round_, home, household):
    if household["need"] == rules.TONIGHT:
        return NAMES["tenants"]
    if household["step"]:
        return NAMES["access"]
    if household["anchor"] in home["near"]:
        return NAMES["neighbour"]
    if household["months"] == max(h["months"] for h in round_["households"]):
        return NAMES["landlords"]
    return NAMES["finance"]


def build(round_, plan, rung):
    out = {"nudge": "", "hint": "", "answer": [], "ghost": {}, "reaches": rules.STAMP_NAMES[rules.judge(round_, round_["best"])["stamp"]]}
    if rung <= 0:
        return out
    household, where = _tightest(round_, plan)
    if household is None:
        out["nudge"] = "Everything the answer needs is already on the table."
        return out
    suits = _suits(round_, household)
    out["nudge"] = "%s: only %d home%s here would suit (%s). Start there." % (
        household["name"], len(suits), "" if len(suits) == 1 else "s", "; ".join(h["name"] for h in suits))
    if rung >= 2:
        home = next(h for h in round_["homes"] if h["id"] == where[household["id"]])
        out["hint"] = "Try %s in %s. That speaks to the %s." % (household["name"], home["name"], _helps(round_, home, household))
        out["ghost"] = {home["id"]: household["id"]}
    if rung >= 3:
        names = {h["id"]: h["name"] for h in round_["households"]}
        out["answer"] = ["%s: %s" % (h["name"], names[round_["best"][h["id"]]] if h["id"] in round_["best"] else "leave empty")
                         for h in round_["homes"]]
        out["ghost"] = dict(round_["best"])
    return out
