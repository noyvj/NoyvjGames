"""Sorting Belt's yard and solver. Pure Python, no DOM, no clock, no luck.

The belt is a binary tree of switches numbered from 0 at the top (switch n feeds 2n+1 on the left and 2n+2 on the right). A switch at 0 sends a log
left, at 1 right; after the last switch the log drops into a bin. A lever throws every switch wired to it. A spring switch throws itself after a
log has passed it. A state is (switches, logs sent)."""

from collections import deque


def route(level, switches):
    """(switches the next log passes, bin it drops into)."""
    node, passed = 0, []
    for _ in range(level["depth"]):
        passed.append(node)
        node = 2 * node + 1 + switches[node]
    return passed, node - (2 ** level["depth"] - 1)


def pull(level, switches, lever):
    new = list(switches)
    for n in level["levers"][lever]:
        new[n] ^= 1
    return new


def send(level, switches, sent):
    """(new switches, bin) for the next log, or (None, bin) when that bin is for another tree."""
    passed, bin_ = route(level, switches)
    if level["bins"][bin_] != level["queue"][sent]:
        return None, bin_
    new = list(switches)
    for n in passed:
        if n in level["springs"]:
            new[n] ^= 1
    return new, bin_


def steps(level, state):
    """(action, new state, cost in pulls) from a state."""
    switches, sent = state
    if sent >= len(level["queue"]):
        return
    new, _ = send(level, switches, sent)
    if new is not None:
        yield "send", (tuple(new), sent + 1), 0
    for i in range(len(level["levers"])):
        yield i, (tuple(pull(level, switches, i)), sent), 1


def solve(level, switches, sent=0):
    """The actions (a lever number or "send") that finish with the fewest pulls, or None when the yard is stuck."""
    start = (tuple(switches), sent)
    cost, back = {start: 0}, {start: None}
    queue = deque([start])
    while queue:
        state = queue.popleft()
        if state[1] == len(level["queue"]):
            path = []
            while back[state]:
                state, action = back[state]
                path.append(action)
            return path[::-1]
        for action, new, price in steps(level, state):
            total = cost[state] + price
            if total < cost.get(new, 1 << 30):
                cost[new], back[new] = total, (state, action)
                if price:
                    queue.append(new)
                else:
                    queue.appendleft(new)
    return None


def fewest(level, switches, sent=0):
    path = solve(level, switches, sent)
    return None if path is None else sum(1 for a in path if a != "send")


def reachable(level):
    """Every state that play can reach from the start: used to prove that no state is a dead end."""
    start = (tuple(level["start"]), 0)
    seen, queue = {start}, deque([start])
    while queue:
        for _, new, _ in steps(level, queue.popleft()):
            if new not in seen:
                seen.add(new)
                queue.append(new)
    return seen


def never_stuck(level):
    return all(solve(level, list(s), n) is not None for s, n in reachable(level))
