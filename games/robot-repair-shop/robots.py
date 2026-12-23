"""Every robot in the shop, shelf by shelf. The data is hand-made and frozen; tests/test_robots.py proves each robot solvable, its fix unique and
its par right."""

import robots_1

SHELVES = (
    {"id": "helpers", "name": "Little Helpers", "blurb": "Three wires each. Press a command, see what moves, then put the cables right.",
     "new": "Press a command and watch: the robot tells you where that port goes.", "robots": robots_1.ROBOTS},
)

ALL_ROBOTS = tuple(r for shelf in SHELVES for r in shelf["robots"])
ORDER = tuple(r.id for r in ALL_ROBOTS)
BY_ID = {r.id: r for r in ALL_ROBOTS}
SHELF_OF = {r.id: k for k, shelf in enumerate(SHELVES) for r in shelf["robots"]}
OPEN_AFTER = 4                                                  # shelf n+1 opens once this many of shelf n are fixed


def shelf_fixed(fixed, k):
    return sum(1 for r in SHELVES[k]["robots"] if r.id in fixed)


def shelf_open(fixed, k):
    """Shelf 1 is always open; each later one opens at OPEN_AFTER of the shelf before. A shelf already started stays open."""
    if k == 0 or any(r.id in fixed for r in SHELVES[k]["robots"]):
        return True
    return shelf_open(fixed, k - 1) and shelf_fixed(fixed, k - 1) >= OPEN_AFTER


def is_open(fixed, robot_id):
    return shelf_open(fixed, SHELF_OF[robot_id])


def next_robot(fixed, robot_id):
    """The next robot after this one (going round once) that is open and not fixed; None when there is none."""
    start = ORDER.index(robot_id)
    for other in ORDER[start + 1:] + ORDER[:start]:
        if other not in fixed and is_open(fixed, other):
            return other
    return None
