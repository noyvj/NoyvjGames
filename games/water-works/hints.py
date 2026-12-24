"""Water Works -- the suggestion ladder: a nudge (who is unhappy and why), a hint (one change, drawn as a ghost) and the answer (a whole plan).

The ladder aims at the valley's cheapest Common ground plan; once the valley already holds Common ground it aims at the cheapest Fair share plan."""

import layout
import model
import voices

TOP_RUNG = {"easy": 3, "normal": 3, "hard": 2}


def target(valley, best_stamp):
    """(plan, the name of what it reaches)"""
    if best_stamp >= model.COMMON:
        return valley["fair"], "Fair share"
    return valley["common"], "Common ground"


def item_name(valley, item):
    for cid, start, to, cap, _cost in valley["channels"]:
        if cid == item:
            return "the %s to %s channel (holds %d)" % (layout.name_of(valley, start), layout.name_of(valley, to), cap)
    for part in valley["parts"]:
        if part[0] == item:
            if part[1] == "filter":
                return "the town's filter works"
            if part[1] == "well":
                return "the %s well" % ("town" if part[2] == "town" else "farm")
            return "the reservoir at the %s" % layout.name_of(valley, part[2])
    return item


def steps(valley, plan, goal):
    """The changes that turn `plan` into `goal`, one at a time, in an order that always fits: remove, buy, turn dials down, turn dials up."""
    out = [{"kind": "remove", "item": i} for i in plan["buy"] if i not in goal["buy"]]
    out += [{"kind": "buy", "item": i} for i in goal["buy"] if i not in plan["buy"]]
    changes = [(c, goal["dials"].get(c, 0), plan["dials"].get(c, 0)) for c in model.channel_ids(valley) if c in goal["buy"]]
    for down in (True, False):
        out += [{"kind": "dial", "item": c, "value": want} for c, want, now in changes if want != now and (want < now) is down]
    return out


def words(valley, step):
    name = item_name(valley, step["item"])
    if step["kind"] == "remove":
        return "Remove %s. Its money comes back in full." % name
    if step["kind"] == "buy":
        return "Buy %s (%d)." % (name, model.costs(valley)[step["item"]])
    return "Set %s to %d%%." % (name, step["value"])


def nudge(valley, plan, result):
    """Who is furthest from content, and why."""
    flows = {y: model.flow(valley, plan["buy"], plan["dials"], y)[0] for y in model.YEARS}
    for year, below in (("normal", model.WARY), ("dry", model.WARY), ("normal", model.CONTENT), ("dry", model.CONTENT)):
        for voice, entry in result["voices"].items():
            if entry[year] < below:
                return "%s are not happy %s. %s" % (
                    voices.NAMES[voice], "in a normal year" if year == "normal" else "in a dry year",
                    voices.reason(valley, voice, plan, entry, year, flows[year]))
    return "Every voice is content in both years. There is nothing left to suggest."


def view(valley, plan, result, best_stamp, rung, level):
    """What the ladder shows now, and the ids to draw as ghosts."""
    goal, reaches = target(valley, best_stamp)
    todo = [] if result["stamp"] == model.FAIR else steps(valley, plan, goal)
    out = {"rung": rung, "limit": TOP_RUNG[level], "nudge": "", "hint": "", "answer": [], "reaches": reaches, "ghosts": []}
    if rung >= 1:
        out["nudge"] = nudge(valley, plan, result)
    if rung >= 2:
        done = "This map already has %s. There is nothing to change." % model.STAMP_NAMES[result["stamp"]]
        out["hint"] = words(valley, todo[0]) if todo else done
        out["ghosts"] = [todo[0]["item"]] if todo else []
    if rung >= 3:
        out["answer"] = [words(valley, s) for s in todo] or ["Nothing to change."]
        out["ghosts"] = [s["item"] for s in todo]
    return out
