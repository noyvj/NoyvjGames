#!/usr/bin/env python3
"""Every wiring of a robot that agrees with the probes so far, by brute force (the check behind the engine's quicker solver.py).

    python3 tools/consistent.py <robot id> [cmd ...]     probe those commands (by number, straight cables, no parts) and list what still fits
"""

import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import robots  # noqa: E402
import rules  # noqa: E402
import solver  # noqa: E402


def every_wiring(bay):
    """Every bay with the same wanted motions and the same kinds of fault, however they are wired inside."""
    kinds = [f for f in rules.FAULTS if f in bay.faults]
    for hidden in itertools.permutations(range(bay.n)):
        for ports in itertools.permutations(range(bay.n), len(kinds)):
            yield rules.Bay(bay.wanted, hidden, dict(zip(kinds, ports)))


def consistent(robot, log, k=0):
    """Hidden wirings of bay k that would have made every probe in the log look exactly as it did."""
    out = []
    for bay in every_wiring(robot.bays[k]):
        if all(_agrees(robot, bay, k, entry) for entry in log):
            out.append(bay)
    return out


def _agrees(robot, bay, k, entry):
    seen = [(port, part or None, robot.bays[k].signal(port, part or None)) for steps in entry["r"] for bk, (port, part) in enumerate(steps) if bk == k]
    got = [bay.signal(port, part) for port, part, _r in seen]
    real = [r for _p, _x, r in seen]
    if len(entry["r"]) == 1:
        return got == real
    return sorted(got, key=repr) == sorted(real, key=repr)


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    robot = robots.BY_ID[argv[0]]
    cables, parts = robot.arrival()
    log = []
    for text in argv[1:]:
        steps = robot.path(cables, parts, int(text))
        log.append({"c": [int(text)], "r": [[[s["port"], s["part"] or ""] for s in steps]]})
    for k in range(len(robot.bays)):
        found = consistent(robot, log, k)
        print("bay %s: %d wiring(s) still fit" % (rules.BAY_NAMES[k], len(found)))
        for bay in found[:20]:
            print("   hidden=%s faults=%s" % ("".join(map(str, bay.hidden)), bay.faults))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
