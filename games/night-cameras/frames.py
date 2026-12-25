"""Night Cameras -- what one camera shows at one frame: plain data (who and what is in each panel) and the same thing in words. A pure function."""

import cast
from world import TIMES


def look(case, n, t):
    camera = case.camera(n)
    out = {"n": n, "name": camera["name"], "t": t, "time": TIMES[t - 1], "down": t in camera["down"], "partial": camera["partial"], "panels": []}
    if out["down"]:
        return out
    objects = case.area["objects"]
    sees = camera["sees"]
    for room in sees:
        things = [(o, case.state_of(o, t)) for o, spec in objects.items() if spec[0] == room]
        out["panels"].append({"room": room, "name": case.room_name(room), "people": case.people_in(room, t), "things": things, "filmed": True})
    apart = {}
    for o in objects:
        if o in camera["shows"] and objects[o][0] not in sees:
            apart.setdefault(objects[o][0], []).append((o, case.state_of(o, t)))
    for room, things in apart.items():
        out["panels"].append({"room": room, "name": case.room_name(room), "people": [], "things": things, "filmed": False})
    return out


def thing_words(case, obj_id, state):
    spec = case.obj(obj_id)
    return "%s is %s" % (spec["name"], spec["new"] if state == "new" else spec["old"])


def sentence(things):
    text = "; ".join(things)
    return text[0].upper() + text[1:]


def words(case, shot):
    """The picture as sentences, for the caption and for screen readers."""
    head = "Camera %d, %s, %s." % (shot["n"], shot["name"], shot["time"])
    if shot["down"]:
        return head + " No signal."
    parts = [head]
    for panel in shot["panels"]:
        things = ["the " + thing_words(case, o, s) for o, s in panel["things"]]
        if panel["filmed"]:
            who = [cast.name(w) for w in panel["people"]]
            seen = ", ".join(who) if who else "nobody"
            parts.append("%s: %s.%s" % (panel["name"], seen, " %s." % sentence(things) if things else ""))
        else:
            parts.append("%s, things only: %s. Who is beside them is out of view." % (panel["name"], "; ".join(things)))
    if not shot["panels"]:
        parts.append("It points at nothing that matters tonight.")
    return " ".join(parts)
