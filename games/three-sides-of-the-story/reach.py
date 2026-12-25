"""Reachability: a breadth-first walk of a story. The tests prove every scene, choice and ending with it, and the hint ladder asks it for the shortest
way to an ending.

Two states are the same for this purpose when they stand in the same scene and agree on everything a later choice can ask about (the stats and flags
named in some `needs`). The reservoir and every other stat cannot open or close a choice, so leaving them out keeps the walk small and loses nothing."""

from collections import deque

from graph import choose, open_choices, start, walk


def _asked(story):
    stats, flags = set(), set()
    for one in story["scenes"].values():
        for c in one["choices"]:
            if c["needs"]:
                (flags if c["needs"][0] == "flag" else stats).add(c["needs"][1])
    return sorted(stats), flags


def _key(state, asked):
    stats, flags = asked
    return (state["scene"], state["ending"], tuple(state["stats"][s] for s in stats), tuple(f for f in state["flags"] if f in flags))


def _search(story, first, first_path, asked):
    """Every distinct state from `first`, nearest first, as (state, choice list)."""
    seen = {_key(first, asked)}
    queue = deque([(first, first_path)])
    while queue:
        state, path = queue.popleft()
        yield state, path
        for i in open_choices(story, state):
            after = choose(story, state, i)
            key = _key(after, asked)
            if key not in seen:
                seen.add(key)
                queue.append((after, path + [i]))


def explore(story):
    """{"scenes", "endings", "used" {(scene, choice)}, "dead" scenes with no open choice, "routes" {ending: choice list}}."""
    scenes, endings, used, dead, routes = set(), set(), set(), set(), {}
    for state, path in _search(story, start(story), [], _asked(story)):
        if state["ending"]:
            endings.add(state["ending"])
            routes.setdefault(state["ending"], path)
            continue
        scenes.add(state["scene"])
        options = open_choices(story, state)
        if not options:
            dead.add(state["scene"])
        used.update((state["scene"], i) for i in options)
    return {"scenes": sorted(scenes), "endings": sorted(endings), "used": used, "dead": sorted(dead), "routes": routes}


def route_to(story, ending, path=()):
    """A choice list that ends at `ending`, keeping as much of `path` as possible; None if there is no way at all."""
    asked = _asked(story)
    path = list(path)
    for keep in range(len(path), -1, -1):
        state = walk(story, path[:keep])
        for found, route in _search(story, state, path[:keep], asked):
            if found["ending"] == ending:
                return route
    return None


def unused(story, found=None):
    found = found or explore(story)
    return [[sid, i] for sid in sorted(story["scenes"]) for i in range(len(story["scenes"][sid]["choices"])) if (sid, i) not in found["used"]]
