"""One step back for the last block placed, moved, resized or removed. It is kept only while the page is open, and only offered
while the ring is still exactly as that change left it. A drag counts as one change: its moves share a gesture number."""

import day as planner
import world
from world import S

_LAST = {}          # key, before, after, gesture, words
CHANGES = ("add", "move", "nudge", "resize", "remove")


def _key():
    char, run = planner.active()
    return "%s:%s:%d" % (S["mode"], char, run["body"]["day"]), run


def _copy(plan):
    return [list(b) for b in plan]


def watched(action):
    def change(req):
        key, run = _key()
        before = _copy(run["plan"])
        result = action(req)
        if (isinstance(result, tuple) and not result[0]) or run["plan"] == before:
            return result
        gesture = world.number(req.get("g"), 1, 10 ** 9)
        same = gesture and _LAST.get("gesture") == gesture and _LAST.get("key") == key and _LAST.get("after") == before
        _LAST.update({"key": key, "before": _LAST["before"] if same else before, "after": _copy(run["plan"]), "gesture": gesture,
                      "words": result if isinstance(result, str) else result[1]})
        return result
    return change


def available(key, run):
    return _LAST.get("key") == key and _LAST.get("after") == run["plan"] and run["pending"] is None


def undo(_req):
    key, run = _key()
    if not available(key, run):
        return False, "There is nothing to take back."
    run["plan"] = _copy(_LAST["before"])
    _LAST.clear()
    return "Put back how it was."


def view_part(view, char, run):
    view["undo"] = _LAST["words"] if available(_key()[0], run) else ""


ACTIONS = {"undo": undo}
