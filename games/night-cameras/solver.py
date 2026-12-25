"""Night Cameras -- the hypothesis solver. It reads only what a set of cameras shows plus the case sheet (start rooms, habits, rooms a cast member never
enters, what each thing needs) and lists every (cause, frame) story that still fits. A case is fair when exactly one story fits and it is the true one.

Every cast member is told apart on screen, so each walker can be worked out on their own: a walker is in a filmed room exactly when a camera shows them
there, and otherwise in some room no working camera covers."""

import itertools

import cast
from world import ALL_CAMERAS, FRAMES


def allowed_rooms(case, who, cams, pins=(), only_frames=None):
    """For each frame 1..12, the rooms `who` may be in. `pins` are (frame, room) facts to assume. `only_frames` limits which frames' footage counts."""
    banned = set(case.banned(who))
    path = case.paths[who]
    out = []
    for t in range(1, FRAMES + 1):
        rooms = {r for r in case.rooms if r not in banned}
        if only_frames is None or t in only_frames:
            covered = case.covered(cams, t)
            true = path[t - 1]
            rooms = {true} if true in covered else rooms - covered
        for frame, room in pins:
            if frame == t:
                rooms &= {room}
        out.append(rooms)
    start = case.known_start(who)
    if start is not None:
        out[0] &= {start}
    return out


def possible(case, who, cams, pins=(), only_frames=None):
    """For each frame, the set of rooms `who` could be in on some walk that fits everything (all empty when no walk fits)."""
    rooms = allowed_rooms(case, who, cams, pins, only_frames)
    habit = cast.PEOPLE[who]["habit"]

    def steps(state):
        room, stayed = state
        if habit == "lingers":
            if stayed < 2:
                return [(room, 2)]
            return [(room, 2)] + [(n, 1) for n in case.near[room]]
        if habit == "rolls":
            return [(n, 0) for n in case.near[room]]
        return [(room, 0)] + [(n, 0) for n in case.near[room]]

    first = 2 if habit == "lingers" else 0
    forward = [{(r, first) for r in rooms[0]}]
    for t in range(1, FRAMES):
        forward.append({s for state in forward[-1] for s in steps(state) if s[0] in rooms[t]})
    alive = [set() for _ in range(FRAMES)]
    alive[FRAMES - 1] = forward[FRAMES - 1]
    for t in range(FRAMES - 2, -1, -1):
        alive[t] = {state for state in forward[t] if any(s in alive[t + 1] for s in steps(state))}
    return [{room for room, _ in states} for states in alive]


def window(case, i, cams):
    """(lo, hi): the change of event i happened after frame lo and no later than frame hi, going by these cameras and the case sheet (the thing was as
    usual at frame 1 and found changed at frame 12). Also returns which camera fixed each end (None for the sheet)."""
    obj = case.events[i]["obj"]
    lo, hi, lo_cam, hi_cam = 1, FRAMES, None, None
    for t in range(1, FRAMES + 1):
        for n in cams:
            camera = case.camera(n)
            if t in camera["down"] or obj not in camera["shows"]:
                continue
            if case.state_of(obj, t) == "old":
                if t > lo:
                    lo, lo_cam = t, n
            elif t < hi:
                hi, hi_cam = t, n
            break
    return lo, hi, lo_cam, hi_cam


def capable(case, i, who):
    need = case.obj(case.events[i]["obj"])["need"]
    return cast.can_change(who, need)


def event_options(case, i, cams):
    """Every (cause, frame) for event i that fits on its own."""
    lo, hi, _a, _b = window(case, i, cams)
    room = case.event_room(i)
    out = []
    for who in case.causes:
        if not capable(case, i, who):
            continue
        if who == "draught":
            out.extend((who, k) for k in range(lo + 1, hi + 1))
            continue
        rooms = possible(case, who, cams)
        out.extend((who, k) for k in range(lo + 1, hi + 1) if room in rooms[k - 1])
    return out


def linked(case, choice):
    """Does this choice of (cause, frame) per event obey the case's link rule?"""
    if len(choice) < 2:
        return True
    (first, k1), (second, k2) = choice[0], choice[1]
    if case.link == "same":
        return first == second and k2 > k1
    if case.link == "after":
        return k2 > k1
    return True


def fits(case, choice, cams):
    """Is this whole story (one (cause, frame) per event) possible?"""
    if not linked(case, choice):
        return False
    pins = {}
    for i, (who, k) in enumerate(choice):
        lo, hi, _a, _b = window(case, i, cams)
        if who not in case.causes or not capable(case, i, who) or not lo < k <= hi:
            return False
        if who != "draught":
            pins.setdefault(who, []).append((k, case.event_room(i)))
    return all(possible(case, who, cams, p)[0] for who, p in pins.items())


def stories(case, cams=ALL_CAMERAS, limit=None):
    """Every whole story that fits these cameras, up to `limit`."""
    options = [event_options(case, i, cams) for i in range(len(case.events))]
    out = []
    for choice in itertools.product(*options):
        if len(choice) == 1 or fits(case, choice, cams):
            out.append(tuple(choice))
            if limit and len(out) >= limit:
                break
    return out


def truth(case):
    return tuple((e["by"], e["k"]) for e in case.events)


def settles(case, cams):
    """These cameras leave exactly the true story."""
    return stories(case, cams, limit=2) == [truth(case)]


def fewest_cameras(case):
    """A smallest set of cameras that settles the case (the first in number order), or None."""
    for size in range(0, len(ALL_CAMERAS) + 1):
        for cams in itertools.combinations(ALL_CAMERAS, size):
            if settles(case, cams):
                return cams
    return None
