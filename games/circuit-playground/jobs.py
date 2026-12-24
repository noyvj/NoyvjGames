"""Circuit Playground -- the thirty Workbench jobs in five sets of six, all open from the start."""

import checks
import jobs_1
import jobs_2
import jobs_3

SETS = (("series", "Series", jobs_1.SERIES), ("parallel", "Parallel", jobs_1.PARALLEL), ("divider", "Divider", jobs_2.DIVIDER),
        ("switches", "Switches", jobs_2.SWITCHES), ("time", "Time", jobs_3.TIME))
ALL = tuple(j for _i, _n, members in SETS for j in members)
BY_ID = {j["id"]: j for j in ALL}
IDS = tuple(BY_ID)


def results(job, board, sol):
    """[(words, met)] for every check of the job on this board."""
    return [(checks.label(c), checks.run(c, board, sol)) for c in job["checks"]]


def passes(job, board, sol):
    return all(checks.run(c, board, sol) for c in job["checks"])
