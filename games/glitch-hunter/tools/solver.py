"""Breadth-first search over every reachable state of a room (dev and tests only; the page never loads this).

explore(room) -> {"glitches": {event: shortest move string}, "clean_exit": shortest move string that reaches the exit with no glitch
(or None), "states": how many}. `without` switches one quirk flag off, to prove which flag causes a glitch; `exit_ends` stops at the
exit, as normal play does (Free Poke does not)."""

from collections import deque

import rules

CAP = 400_000


class TooBig(Exception):
    pass


def explore(room, without=None, cap=CAP, exit_ends=False):
    if without:
        room = rules.Room(dict(room.data, quirks=tuple(f for f in room.flags if f != without)))
    glitches = {}
    seen = {room.start: ""}
    queue = deque([room.start])
    while queue:
        state = queue.popleft()
        path = seen[state]
        if exit_ends and path and state.you == room.exit:        # normal play: the attempt is over (Free Poke carries on)
            continue
        for action in rules.ACTIONS:
            result = rules.step(room, state, action)
            if result is None:
                continue
            new, events = result
            for event in events:
                glitches.setdefault(event, path + action)
            if new not in seen:
                seen[new] = path + action
                queue.append(new)
                if len(seen) > cap:
                    raise TooBig(room.id)
    return {"glitches": glitches, "clean_exit": clean_exit(room), "states": len(seen)}


def clean_exit(room):
    """The shortest way out that breaks no rule."""
    seen = {room.start}
    queue = deque([(room.start, "")])
    while queue:
        state, path = queue.popleft()
        for action in rules.ACTIONS:
            result = rules.step(room, state, action)
            if result is None or result[1]:
                continue
            new = result[0]
            if new.you == room.exit:
                return path + action
            if new not in seen:
                seen.add(new)
                queue.append((new, path + action))
    return None
