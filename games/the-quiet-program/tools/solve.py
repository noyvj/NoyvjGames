#!/usr/bin/env python3
"""Print the fewest advice lines and one best plan for an Evening: tools/solve.py c3e2 [c3e3 ...]."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import evenings  # noqa: E402
import plan  # noqa: E402
import solver  # noqa: E402

for eid in sys.argv[1:] or evenings.ORDER:
    best = solver.solve(plan.Evening(evenings.BY_ID[eid]))
    if best is None:
        print(eid, "cannot be delivered in full")
    else:
        print(eid, "par", plan.lines_in(best), "ref", best)
