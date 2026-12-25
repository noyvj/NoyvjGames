"""Dev tool (never loaded by the page): try every possible assignment of a round.

    python3 games/housing-board/tools/assign.py r01      # counts per stamp for one round
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import rules  # noqa: E402


def all_assignments(round_):
    """Every way to give each home one household or nobody, no household twice."""
    homes = [h["id"] for h in round_["homes"]]
    people = [h["id"] for h in round_["households"]]

    def walk(i, used, current):
        if i == len(homes):
            yield dict(current)
            return
        yield from walk(i + 1, used, current)
        for who in people:
            if who not in used:
                used.add(who)
                current[homes[i]] = who
                yield from walk(i + 1, used, current)
                del current[homes[i]]
                used.discard(who)

    yield from walk(0, set(), {})


def survey(round_):
    """{'total', 'by_stamp': [n0, n1, n2, n3], 'best': {stamp: first assignment reaching at least it}, 'housed': ids housed in some Settlement}."""
    counts, best, housed, total = [0, 0, 0, 0], {}, set(), 0
    for a in all_assignments(round_):
        total += 1
        stamp = rules.judge(round_, a)["stamp"]
        counts[stamp] += 1
        if stamp:
            housed.update(a.values())
        for level in range(1, stamp + 1):
            if level not in best or len(a) > len(best[level]):
                best[level] = a
    return {"total": total, "by_stamp": counts, "best": best, "housed": housed}


if __name__ == "__main__":
    import rounds
    for rid in sys.argv[1:] or rounds.ORDER:
        info = survey(rounds.BY_ID[rid])
        print(rid, info["total"], info["by_stamp"])
