"""Night Cameras -- what to say about a wrong answer, and the three suggestion rungs. Both are worked out from the solver, never written by hand."""

import cast
import solver
from world import ALL_CAMERAS, FRAMES, TIMES


def _where(case, camera_n, who, t):
    return "Camera %d shows %s in the %s at %s." % (camera_n, cast.name(who), case.room_name(case.paths[who][t - 1]), TIMES[t - 1])


def why_wrong(case, i, who, k, plain):
    """(frame, sentence) saying what contradicts "`who` changed thing i at frame `k`", or None if nothing rules it out on its own.
    `plain` (Hard) keeps only the frame."""
    thing = case.obj(case.events[i]["obj"])
    name = cast.name(who)
    if not solver.capable(case, i, who):
        return k, "The case sheet rules it out: %s could not have changed the %s." % (name, thing["name"])
    lo, hi, lo_cam, hi_cam = solver.window(case, i, ALL_CAMERAS)
    if not lo < k <= hi:
        frame, cam = (lo, lo_cam) if k <= lo else (hi, hi_cam)
        state = thing["old"] if k <= lo else thing["new"]
        if plain:
            return frame, "Frame %s contradicts that." % TIMES[frame - 1]
        source = "Camera %d" % cam if cam else "The case sheet"
        return frame, "%s has the %s %s at %s, so it did not change at %s." % (source, thing["name"], state, TIMES[frame - 1], TIMES[k - 1])
    if who == "draught":
        return None
    room = case.event_room(i)
    pin = ((k, room),)
    if solver.possible(case, who, ALL_CAMERAS, pin)[0]:
        return None
    if not solver.possible(case, who, ALL_CAMERAS, pin, only_frames=())[0]:
        return k, ("The case sheet rules it out: by its rules %s could not be in the %s at %s." % (name, case.room_name(room), TIMES[k - 1]))
    for t in sorted(range(1, FRAMES + 1), key=lambda f: (abs(f - k), f)):
        if not solver.possible(case, who, ALL_CAMERAS, pin, only_frames=(t,))[0]:
            if plain:
                return t, "Frame %s contradicts that." % TIMES[t - 1]
            true = case.paths[who][t - 1]
            camera = case.camera_on(true, t, ALL_CAMERAS)
            if camera:
                return t, "%s From there %s could not be in the %s at %s." % (_where(case, camera, who, t), name, case.room_name(room), TIMES[k - 1])
            camera = case.camera_on(room, t, ALL_CAMERAS)
            seen = "Camera %d" % camera if camera else "The footage"
            return t, "%s does not show %s at %s, which leaves no way to be in the %s at %s." % (
                seen, name, TIMES[t - 1], case.room_name(room), TIMES[k - 1])
    for upto in range(1, FRAMES + 1):
        if not solver.possible(case, who, ALL_CAMERAS, pin, only_frames=range(1, upto + 1))[0]:
            return upto, "Taken together, the footage up to %s leaves %s no way to be there at %s." % (TIMES[upto - 1], name, TIMES[k - 1])
    return None


def wrong_answer(case, choice, plain):
    """The sentence for a wrong whole answer: the first part that does not hold, and why."""
    truth = solver.truth(case)
    for i, ((who, k), right) in enumerate(zip(choice, truth)):
        if (who, k) == right:
            continue
        lead = "" if len(choice) == 1 else ("The first part does not hold. " if i == 0 else "The second part does not hold. ")
        found = why_wrong(case, i, who, k, plain)
        if found:
            return lead + found[1]
        if len(choice) > 1:
            link = "one and the same did both, one after the other" if case.link == "same" else "the second only happened after the first"
            return lead + "Each half could be argued on its own, but not with the other: %s." % link
        return lead + "The footage does not rule that out, but it is not what the other views add up to."
    return ""


def moment(case):
    """(event index, frame) of the first change: where the suggestions point."""
    return 0, case.events[0]["k"]


def key_camera(case):
    """The camera of the smallest set whose footage matters most: without it the most other stories would still fit."""
    key = case.data["key"]
    return max(key, key=lambda n: (len(solver.stories(case, tuple(c for c in key if c != n), limit=40)), -n))


def nudge(case):
    parts = []
    for i, event in enumerate(case.events):
        thing = case.obj(event["obj"])["name"]
        parts.append("the %s changed around %s" % (thing, TIMES[event["k"] - 1]))
    return "Look closely: %s. Check the frames either side." % " and ".join(parts)


def hint(case):
    n = key_camera(case)
    camera = case.camera(n)
    also = [str(c) for c in case.data["key"] if c != n]
    if not also:
        more = " It is enough on its own."
    elif len(also) == 1:
        more = " Camera %s finishes the job." % also[0]
    else:
        more = " Cameras %s and %s finish the job." % (", ".join(also[:-1]), also[-1])
    return "Watch camera %d (%s). Go through every frame and note who is there, and who is not.%s" % (n, camera["name"], more)


def answer(case):
    parts = []
    for event in case.events:
        thing = case.obj(event["obj"])["name"]
        parts.append("%s, at %s, with the %s" % (cast.name(event["by"]), TIMES[event["k"] - 1], thing))
    return "It was " + "; then ".join(parts) + "."


def route(case):
    """Cells "who|frame" -> room of the walk of whoever did it (shown as a suggestion, never written into the notes)."""
    out = {}
    for event in case.events:
        who = event["by"]
        if who != "draught":
            for t in range(1, FRAMES + 1):
                out["%s|%d" % (who, t)] = case.paths[who][t - 1]
    return out
