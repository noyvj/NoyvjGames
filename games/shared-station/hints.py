"""Shared Station -- the suggestion ladder, only ever opened on request: a nudge (which game), a hint (which room and
deed), then the answer (where to start). Difficulty changes only how far and how fast the ladder opens."""

import deeds

LEVELS = ("easy", "normal", "hard")


def top(level):
    return 2 if level == "hard" else 3


def next_rung(current, level):
    """The rung after one press. Easy opens the nudge and the hint together."""
    step = 2 if level == "easy" and current == 0 else current + 1
    return min(step, top(level))


def view(room_id, rung, level, facts):
    deed = deeds.BY_ID[room_id]
    ring = deeds.RINGS[deeds.ring_of(room_id)]
    name = deeds.game_name(deed)
    rung = min(rung, top(level))
    note = ""
    if rung >= 3 and deed["game"] in deeds.ACCOUNT_GAMES:
        note = ("%s keeps its save in your account or under a save code: sign in or press Save there, then come back "
                "and press Look again." % name)
    return {
        "target": room_id, "number": deeds.number(room_id), "rung": rung,
        "nudge": "A light waits in %s, in the %s." % (name, ring["name"]) if rung >= 1 else "",
        "hint": "Room %d, %s: %s" % (deeds.number(room_id), deed["room"], deeds.text(deed)) if rung >= 2 else "",
        "answer": "Open %s. %s" % (name, deed["place"]) if rung >= 3 else "",
        "href": "../%s/" % deed["game"] if rung >= 3 else "",
        "game_name": name, "note": note,
        "progress": "%d of %d" % (deeds.have(deed, facts), deeds.need(deed)) if rung >= 2 else "",
    }
