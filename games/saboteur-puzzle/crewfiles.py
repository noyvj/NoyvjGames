"""Saboteur Puzzle -- the crew files: each of the 24 has three beats to see (honest, untrue, saboteur), filled by closing cases."""

import cases
import statements
from crew import CREW, CREW_IDS

BEATS = ("honest", "untrue", "saboteur")
LABELS = {"honest": "seen telling only the truth", "untrue": "caught saying something untrue", "saboteur": "found to be a saboteur"}
TOTAL_BEATS = len(CREW_IDS) * len(BEATS)


def beats_of(case):
    """The "name:beat" strings a closed case shows."""
    culprits = tuple(case["answer"])
    wrong = {st[0] for st in case["statements"] if not statements.truth(case, st[1:], case["world"], culprits)}
    out = set()
    for p, who in enumerate(case["crew"]):
        out.add("%s:%s" % (who, "untrue" if p in wrong else "honest"))
        if p in culprits:
            out.add("%s:saboteur" % who)
    return out


def collected(solved_ids, extra):
    out = set(b for b in extra if valid(b))
    for case_id in solved_ids:
        if case_id in cases.BY_ID:
            out |= beats_of(cases.BY_ID[case_id])
    return out


def valid(beat):
    if not isinstance(beat, str) or beat.count(":") != 1:
        return False
    who, kind = beat.split(":")
    return who in CREW and kind in BEATS


def view(have):
    out = []
    for who in CREW_IDS:
        person = CREW[who]
        seen = [b for b in BEATS if "%s:%s" % (who, b) in have]
        out.append({"id": who, "name": person["name"], "job": person["job"], "height": person["height"], "seen": [LABELS[b] for b in seen],
                    "missing": [LABELS[b] for b in BEATS if b not in seen], "lines": list(person["lines"][:len(seen)]), "full": len(seen) == 3})
    return out
