"""Anomaly Catalogue -- the hint ladder (Nudge, Hint, Answer). Nothing is shown unasked; hints are free."""

import scene

MEANINGS = {
    "missing": "something that was there is not",
    "added": "something new that was not there",
    "moved": "the same thing in another place",
    "changed": "the same thing with a different shape or state",
    "light": "a light that is not how it was left",
    "impossible": "something that cannot happen, even if it is new",
    "sound": "a noise, shown as a sound mark",
}


def cap(level):
    """Hard has no Answer rung."""
    return 2 if level == "hard" else 3


def view(anomaly, rung, level):
    """anomaly: the next unfiled one in the room, or None. rung: how many rungs are open."""
    rung = min(rung, cap(level))
    out = {"rung": rung, "cap": cap(level), "nudge": "", "hint": "", "answer": "", "rects": []}
    if anomaly is None:
        out["rung"] = 0
        return out
    where = scene.quadrant(anomaly["rects"][0])
    if rung >= 1:
        out["nudge"] = "Something is still different in the %s of the room." % where
    if rung >= 2:
        out["hint"] = "The next one to file is of the kind %s: %s." % (scene.KIND_NAMES[anomaly["kind"]], MEANINGS[anomaly["kind"]])
    if rung >= 3:
        out["answer"] = "It is the %s, %s. It is circled in both frames." % (anomaly["name"], where)
        out["rects"] = anomaly["rects"]
    return out
