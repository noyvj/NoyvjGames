"""Dev tool and proof: every brief and arrangement can be met from the starter set alone (not loaded by the page).

    python3 tools/brief_solver.py        print one solution for each job, or fail"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import briefs  # noqa: E402
import catalogue  # noqa: E402
import rooms  # noqa: E402
import solver  # noqa: E402


def prove(job_id, objects=None):
    """A layout (list of ids) meeting this job from `objects` (the starter set by default), checked again by the judge. None if there is none."""
    _id, room, _kind, _text, clauses, _note = rooms.JOBS[job_id]
    pool = objects if objects is not None else [catalogue.MUSEUM[i] for i in catalogue.STARTER_IDS]
    answer = solver.solve(room["slots"], clauses, pool)
    if answer is None:
        return None
    by_id = {o["id"]: o for o in pool}
    placed = [(kind, by_id[oid]) for kind, oid in zip(room["slots"], answer) if oid]
    assert briefs.met(clauses, placed), job_id
    assert len({o["id"] for _k, o in placed}) == len(placed), job_id
    return answer


def main():
    failed = []
    for job_id, _room, _kind, text, _clauses, _note in rooms.jobs():
        answer = prove(job_id)
        print(job_id, text, "->", answer)
        if answer is None:
            failed.append(job_id)
    if failed:
        raise SystemExit("unsatisfiable from the starter set: %s" % failed)
    print("all %d jobs can be met from the starter set" % len(rooms.JOBS))


if __name__ == "__main__":
    main()
