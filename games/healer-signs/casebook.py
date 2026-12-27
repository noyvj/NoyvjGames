"""How invented ailments add up to the signs a visitor shows, and the search over every possible diagnosis. No DOM.

A case has `signs` (words), `ailments` ({"name", "signs": [sign numbers], "hush": [sign numbers]}), `counts` (how many ailments the visitor may
have) and `shown` (per sign: 0 not at all, 1 faintly, 2 strongly, None the visitor cannot say). A sign's strength is the number of the visitor's
ailments that cause it (two or more shows strongly); an ailment that hushes a sign hides it completely. In a case without `strengths`, a sign
is only there or not there."""

import itertools


def combine(case, picked):
    """The signs the ailments in `picked` would show together, one number per sign."""
    hushed = {s for i in picked for s in case["ailments"][i]["hush"]}
    out = []
    for s in range(len(case["signs"])):
        n = 0 if s in hushed else sum(1 for i in picked if s in case["ailments"][i]["signs"])
        out.append(min(n, 2 if case["strengths"] else 1))
    return out


def matches(case, picked):
    got = combine(case, picked)
    return all(seen is None or seen == got[s] for s, seen in enumerate(case["shown"]))


def solutions(case, cap=99):
    out = []
    for n in case["counts"]:
        for picked in itertools.combinations(range(len(case["ailments"])), n):
            if matches(case, picked):
                out.append(list(picked))
                if len(out) >= cap:
                    return out
    return out
