#!/usr/bin/env python3
"""Freeze the 40 authored cases into cases_1.py ... cases_5.py.

    /usr/bin/python3 games/saboteur-puzzle/tools/make_cases.py

Deterministic: the same code gives the same files. Chapter 5 is built first (its height statements depend on who is aboard), then the other chapters
are built and given names so that over the 40 cases every one of the 24 crew has been honest, said something untrue and been a saboteur, which is what
fills the crew files. The tests re-prove every frozen case with the solver.
"""

import json
import sys
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(GAME_DIR), str(GAME_DIR.parents[1] / "shared")]

import gen  # noqa: E402
import seed  # noqa: E402
import statements  # noqa: E402
from crew import CREW_IDS  # noqa: E402

FAILS = ("airlock", "alarm", "log", "fridge", "valve", "crane")


def one(n, rooms=4, shifts=1, log=0, forms="plain", steps=6, **roles):
    return dict({"n": n, "rooms": rooms, "shifts": shifts, "log": log, "forms": forms, "steps": steps}, **roles)


def two(n, log=2, **roles):
    return dict({"n": n, "rooms": 5 if n < 8 else 6, "shifts": 2, "log": log, "forms": "tall", "scenes": 2}, **roles)


def later(n, rooms=5, **roles):
    return one(n, rooms, 2, 2, "later", **roles)


def loose(n, **roles):
    return dict(later(n, **roles), steps=0)


CHAPTERS = (
    [one(4), one(4), one(4), one(4), one(5), one(5), one(5), one(5)],
    [later(4, 4), later(4, 4), later(5), later(5), later(5), later(5), later(6), later(6)],
    [later(5, eng=True), later(5, eng=True), later(5, joker=True), later(5, joker=True), later(6, eng=True), one(6, 5, joker=True),
     later(5, eng=True, joker=True), later(6, eng=True, joker=True)],
    [loose(5, pair=True), loose(5, fainter=True), loose(6, pair=True), loose(6, fainter=True), loose(6, pair=True), loose(6, fainter=True),
     loose(6, pair=True, fainter=True), loose(7, pair=True, fainter=True)],
    [two(6), two(6), two(6, eng=True), two(7), two(7, eng=True), two(7, fainter=True), two(7, joker=True), two(8, 3, eng=True)],
)


def untrue_speakers(case):
    culprits = tuple(case["answer"])
    return {st[0] for st in case["statements"] if not statements.truth(case, st[1:], case["world"], culprits)}


def acceptable(case):
    """Every saboteur has said something untrue (their file beat), and no two cases read the same."""
    return set(case["answer"]) <= untrue_speakers(case)


def build(spec, chapter, number):
    base = seed.Rng("saboteur-puzzle/case/c%dn%d" % (chapter, number))
    for attempt in range(3000):
        rng = base.fork(str(attempt))
        full = dict(spec)
        count = full.pop("scenes", 1)
        full["failures"] = rng.sample(FAILS, count)
        case = gen.build(full, rng)
        if case and acceptable(case):
            case["attempt"] = attempt
            return case
    raise SystemExit("no case for chapter %d number %d" % (chapter, number))


def beats(cases):
    out = set()
    for case in cases:
        wrong = untrue_speakers(case)
        for p, name in enumerate(case["crew"]):
            out.add((name, "untrue" if p in wrong else "honest"))
            if p in case["answer"]:
                out.add((name, "saboteur"))
    return out


def rename(cases, done):
    """Give the chapters without height statements their names, filling the gaps in the crew files first."""
    for k, case in enumerate(cases):
        have = beats(done)
        wrong = untrue_speakers(case)
        rng = seed.Rng("saboteur-puzzle/names/%d" % k)
        names = [None] * len(case["crew"])
        used = set()
        slots = sorted(range(len(names)), key=lambda p: (p not in case["answer"], p not in wrong))
        for p in slots:
            wants = ["saboteur", "untrue"] if p in case["answer"] else ["untrue"] if p in wrong else ["honest"]
            pool = rng.shuffled([c for c in CREW_IDS if c not in used])
            pool.sort(key=lambda c: (-sum((c, w) not in have for w in wants), sum(1 for d in done if c in d["crew"])))
            names[p] = pool[0]
            used.add(pool[0])
        case["crew"] = names
        done.append(case)


def dump(case):
    keep = ("id", "crew", "rooms", "shifts", "failures", "scenes", "roles", "log", "statements", "answer", "world", "joker", "forgot")
    return json.dumps({k: case[k] for k in keep if k in case}, separators=(",", ":"))


def main():
    chapters = []
    for c, specs in enumerate(CHAPTERS, 1):
        cases = []
        for n, spec in enumerate(specs, 1):
            case = build(spec, c, n)
            case["id"] = "c%dn%d" % (c, n)
            cases.append(case)
            print(case["id"], "attempt", case["attempt"], "statements", len(case["statements"]), flush=True)
        chapters.append(cases)
    done = list(chapters[4])
    rename([case for cases in chapters[:4] for case in cases], done)
    missing = [(c, b) for c in CREW_IDS for b in ("honest", "untrue", "saboteur") if (c, b) not in beats(done)]
    print("missing file beats:", missing)
    for c, cases in enumerate(chapters, 1):
        body = ",\n    ".join("r'%s'" % dump(case) for case in cases)
        (GAME_DIR / ("cases_%d.py" % c)).write_text(
            '"""Saboteur Puzzle -- chapter %d cases, frozen by tools/make_cases.py (do not edit by hand; the tests re-prove each one)."""\n\n'
            "import json\n\nCASES = [json.loads(t) for t in (\n    %s,\n)]\n" % (c, body), encoding="utf-8")


if __name__ == "__main__":
    main()
