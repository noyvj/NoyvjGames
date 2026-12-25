"""Night Cameras -- the who-was-where notebook. The marks are the player's; the game never writes one by itself. It can point out a mark that the
footage they have watched does not agree with (a setting on the page).

A mark is keyed "who|frame|room": 1 seen there, 2 not there, 3 maybe."""

import cast
from world import FRAMES, TIMES

SEEN, NOT_THERE, MAYBE = 1, 2, 3
MARK_WORDS = {SEEN: "Seen", NOT_THERE: "Not there", MAYBE: "Maybe"}


def key(who, t, room):
    return "%s|%d|%s" % (who, t, room)


def parse(case, text):
    """(who, t, room) of a mark key that fits this case, or None."""
    parts = text.split("|") if isinstance(text, str) else []
    if len(parts) != 3 or parts[0] not in case.actors or parts[2] not in case.rooms or not parts[1].isdigit():
        return None
    t = int(parts[1])
    if not 1 <= t <= FRAMES or parts[1] != str(t):
        return None
    return parts[0], t, parts[2]


def contradictions(case, marks, watched):
    """Mark key -> why the watched footage (or another mark) says otherwise."""
    out = {}
    seen_at = {}
    for text, mark in marks.items():
        who, t, room = parse(case, text)
        if mark == SEEN:
            seen_at.setdefault((who, t), []).append(text)
    for text, mark in marks.items():
        who, t, room = parse(case, text)
        true = case.paths[who][t - 1]
        camera = case.camera_on(true, t, watched)
        here = case.camera_on(room, t, watched)
        name, when = cast.name(who), TIMES[t - 1]
        if mark == SEEN:
            if camera and true != room:
                out[text] = "Camera %d shows %s in the %s at %s." % (camera, name, case.room_name(true), when)
            elif here and true != room:
                out[text] = "Camera %d shows the %s without %s at %s." % (here, case.room_name(room), name, when)
            elif len(seen_at[(who, t)]) > 1:
                out[text] = "%s is marked as seen in two rooms at %s." % (name, when)
        elif mark == NOT_THERE and here and true == room:
            out[text] = "Camera %d shows %s there at %s." % (here, name, when)
    return out


def cycle(mark):
    """blank -> seen -> not there -> maybe -> blank."""
    return (mark + 1) % 4
