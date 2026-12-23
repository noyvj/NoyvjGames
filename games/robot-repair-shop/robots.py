"""Every robot in the shop, shelf by shelf. The data is hand-made and frozen; tests/test_robots.py proves each robot solvable, its fix unique and
its par right."""

import robots_1
import robots_2
import robots_3
import robots_4
import robots_5
import robots_6

SHELVES = (
    {"id": "helpers", "name": "Little Helpers", "blurb": "Three wires each. Press a command, see what moves, then put the cables right.",
     "new": "Press a command and watch: the robot tells you where that port goes.", "robots": robots_1.ROBOTS},
    {"id": "folk", "name": "Four-Wire Folk", "blurb": "Four cables each. The same idea with one more wire to hold in your head.",
     "new": "Four ports now. Probing three is enough to work out the fourth.", "robots": robots_2.ROBOTS},
    {"id": "inverters", "name": "Inverters", "blurb": "One port swaps left and right. The inverter in the bin puts it straight.",
     "new": "A port here swaps left and right. Fit the inverter into that port.", "robots": robots_3.ROBOTS},
    {"id": "stuck", "name": "Stuck Wires", "blurb": "One port never fires until the bypass is in it. Some also swap sides.",
     "new": "A dead port: fit the bypass to make it speak. Its movement stays secret until you do.", "robots": robots_4.ROBOTS},
    {"id": "chains", "name": "Chains", "blurb": "Two robots wired in series. One press shows the front half and the back half.",
     "new": "A chain: the front half's movement feeds the back half. Move cables in both patch bays.", "robots": robots_5.ROBOTS},
    {"id": "big", "name": "The Big Ones", "blurb": "Six wires and every part: one port swaps sides, one is dead, one fires twice.",
     "new": "Six ports and three faults. The delay buffer stops a port that fires twice.", "robots": robots_6.ROBOTS},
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
