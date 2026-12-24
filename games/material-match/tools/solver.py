#!/usr/bin/env python3
"""Prove every brief is fair. For each brief: at least one set of picks works, the stored answer is one of them, a
ranked part has exactly one winner that leads the runner-up by at least 10%, and no limit sits within 10% of a figure
that could flip the answer. Run by the tests; `python3 tools/solver.py` prints what it found."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import briefs  # noqa: E402
import check  # noqa: E402
import materials  # noqa: E402
import rules  # noqa: E402

MARGIN = 0.1
EPS = 1e-9


def near_limits(brief):
    """Materials that pass every other rule of a part and have a figure within 10% of a limit: none are allowed."""
    out = []
    for part in brief["parts"]:
        for n, rule in enumerate(part["need"]):
            if rule[0] not in ("min", "max"):
                continue
            prop, limit = rule[1], rule[2]
            others = [r for i, r in enumerate(part["need"]) if i != n]
            for mid in materials.IDS:
                pair = materials.value(mid, prop)
                if pair is None or not all(rules.passes(mid, r) for r in others):
                    continue
                low, high = pair
                if not (high <= limit * (1 - MARGIN) + EPS or low >= limit * (1 + MARGIN) - EPS):
                    out.append("%s/%s: %s %s %s..%s is too close to %s" % (brief["id"], part["id"], mid, prop, low, high, limit))
    return out


def near_factors(brief):
    out = []
    pools = [check.candidates(p) for p in brief["parts"]]
    for rule in brief.get("pair", ()):
        if rule[0] != "differ":
            continue
        for a in pools[0]:
            for b in pools[1]:
                va, vb = materials.value(a, rule[1]), materials.value(b, rule[1])
                if va is None or vb is None:
                    continue
                ratios = (va[0] / vb[1], vb[0] / va[1], va[1] / vb[0], vb[1] / va[0])
                if any(rule[2] * (1 - MARGIN) + EPS < r < rule[2] * (1 + MARGIN) - EPS for r in ratios):
                    out.append("%s: %s and %s are too close to the factor %s" % (brief["id"], a, b, rule[2]))
    return out


def weak_margins(brief):
    out = []
    sets = check.valid_sets(brief)
    tops = check.winners(brief)
    for i, part in enumerate(brief["parts"]):
        best = part.get("best")
        if not best:
            continue
        if len(tops.get(i, [])) != 1:
            out.append("%s/%s: %d winners" % (brief["id"], part["id"], len(tops.get(i, []))))
            continue
        winner = tops[i][0]
        for mid in {s[i] for s in sets} - {winner}:
            other = materials.value(mid, best[0])
            if other is None:
                continue
            mine = materials.value(winner, best[0])
            ahead = mine[1] <= other[0] * (1 - MARGIN) + EPS if best[1] == "low" else mine[0] >= other[1] * (1 + MARGIN) - EPS
            if not ahead:
                out.append("%s/%s: %s does not beat %s by 10%% on %s" % (brief["id"], part["id"], winner, mid, best[0]))
    return out


def problems(brief):
    out = []
    if not check.valid_sets(brief):
        return ["%s: nothing on the shelf does it" % brief["id"]]
    if set(brief["answer"]) != {p["id"] for p in brief["parts"]} or not check.judge(brief, brief["answer"])["cleared"]:
        out.append("%s: the stored answer does not clear it" % brief["id"])
    return out + near_limits(brief) + near_factors(brief) + weak_margins(brief)


def main():
    found = [p for b in briefs.ALL for p in problems(b)]
    for b in briefs.ALL:
        print(b["id"], b["title"], "->", len(check.valid_sets(b)), "valid set(s), winners", check.winners(b) or "-")
    print("\n".join(found) or "every brief is fair")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
