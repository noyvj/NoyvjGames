#!/usr/bin/env python3
"""Developer tool: print each wood's shortest route, how many states it has and whether it has dead ends.

    /usr/bin/python3 games/fog-rescue/tools/solve.py [wood-id ...]
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import solver  # noqa: E402
import wood    # noqa: E402
import woods   # noqa: E402


def main():
    for data in woods.ALL:
        if len(sys.argv) > 1 and data["id"] not in sys.argv[1:]:
            continue
        wd = wood.Wood(data)
        route = solver.solve(wd)
        print("%s  %-24s par %d  found %s  states %d  dead %d" % (
            data["id"], data["name"], data["par"], [n + 1 for n in route] if route is not None else "NONE",
            len(solver.reachable(wd)), len(solver.dead_states(wd))))


if __name__ == "__main__":
    main()
