"""Calibration Bench's mechanics: knobs move several needles at once. Pure functions, no DOM.

Each knob has a list of positions; "table" gives what it adds to every gauge at each one, and "home" is where it starts. A needle reads the gauge's base
plus all the knobs' additions. A turn that would push any needle off the dial (0 to 12) cannot be made."""

from collections import deque

LOW, HIGH = 0, 12


def home(level):
    return tuple(k["home"] for k in level["knobs"])


def reading(level, positions):
    out = list(level["base"])
    for knob, at in zip(level["knobs"], positions):
        for g, add in enumerate(knob["table"][at]):
            out[g] += add
    return out


def on_scale(level, positions):
    return all(LOW <= v <= HIGH for v in reading(level, positions))


def turned(level, positions, knob, by):
    """The positions after one click, or None if the knob is at its end or a needle would leave the dial."""
    at = positions[knob] + by
    if not 0 <= at < len(level["knobs"][knob]["table"]):
        return None
    after = positions[:knob] + (at,) + positions[knob + 1:]
    return after if on_scale(level, after) else None


def paths(level, start):
    """Every state reachable from `start`: {state: previous state}."""
    came, queue = {start: None}, deque([start])
    while queue:
        state = queue.popleft()
        for knob in range(len(state)):
            for by in (1, -1):
                after = turned(level, state, knob, by)
                if after is not None and after not in came:
                    came[after] = state
                    queue.append(after)
    return came


def clicks(level, positions):
    """Clicks away from the starting positions."""
    return sum(abs(a - b) for a, b in zip(positions, home(level)))


def matched(level, positions):
    return reading(level, positions) == list(level["target"])


def best(level):
    """The reachable matching positions fewest clicks from home, or None."""
    found = [s for s in paths(level, home(level)) if matched(level, s)]
    return min(found, key=lambda s: (clicks(level, s), s)) if found else None


def route(level, start, goal):
    """The shortest list of (knob, by) clicks from start to goal, or None."""
    came = paths(level, goal)          # searched backwards: every click can be undone
    if start not in came:
        return None
    steps, state = [], start
    while state != goal:
        nxt = came[state]
        knob = next(i for i in range(len(state)) if state[i] != nxt[i])
        steps.append((knob, nxt[knob] - state[knob]))
        state = nxt
    return steps
