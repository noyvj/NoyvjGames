"""Fog Rescue -- the search that proves a wood can be finished. Breadth first over (lit lantern, where everyone is), so the first answer found is one of
the shortest. The page uses it for "Can I still reach home?" and the hints; the tests use it to prove every wood and its stored par."""

from collections import deque


def solve(wood, start=None, limit=200000):
    """The shortest list of lantern numbers that brings everyone home from `start` (default: the first state), [] if they are home already, or None
    if no order of lanterns can do it. `limit` bounds the states looked at; the tests prove no wood comes near it."""
    start = wood.first_state() if start is None else start
    if wood.home(start):
        return []
    came = {start: None}
    todo = deque([start])
    while todo and len(came) <= limit:
        state = todo.popleft()
        for lantern in wood.links[state[0]]:
            after = wood.light(state, lantern)[0]
            if after in came:
                continue
            came[after] = (state, lantern)
            if wood.home(after):
                route = []
                while came[after] is not None:
                    after, step = came[after]
                    route.append(step)
                return route[::-1]
            todo.append(after)
    return None


def reachable(wood, limit=200000):
    """Every state that can be reached from the start, and the ones that are home. For the dev tool and the tests."""
    start = wood.first_state()
    seen = {start: []}
    todo = deque([start])
    while todo and len(seen) <= limit:
        state = todo.popleft()
        if wood.home(state):
            continue
        for lantern in wood.links[state[0]]:
            after = wood.light(state, lantern)[0]
            seen[state].append(after)
            if after not in seen:
                seen[after] = []
                todo.append(after)
    return seen


def dead_states(wood):
    """The reachable states from which nobody can be brought home any more (Step back or Restore always gets out of them)."""
    graph = reachable(wood)
    back = {state: [] for state in graph}
    for state, nexts in graph.items():
        for after in nexts:
            back[after].append(state)
    alive = [s for s in graph if wood.home(s)]
    good = set(alive)
    while alive:
        for state in back[alive.pop()]:
            if state not in good:
                good.add(state)
                alive.append(state)
    return [s for s in graph if s not in good]
