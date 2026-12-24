"""Saboteur Puzzle -- the notebook: the player's marks, and the contradiction check that says which of them cannot all be right.

Marks are only ever the player's. The game never fills one in. A mark key is "s<statement>", "c<person>" or "g<person>.<shift>.<room>"."""


def empty():
    return {"s": {}, "c": {}, "g": {}}


def keys(marks):
    return ["s%s" % k for k in sorted(marks["s"])] + ["c%s" % k for k in sorted(marks["c"]) if marks["c"][k] != "L"] + ["g%s" % k for k in sorted(marks["g"])]


def consistent(case, marks, chosen):
    """Can the case still be true with just the marks named in `chosen`?"""
    literals, honest, accused = [], [], []
    for key in chosen:
        kind, rest = key[0], key[1:]
        if kind == "s":
            st = case.statements[int(rest)]
            literals.append((st[1:], marks["s"][rest] == "T"))
        elif kind == "c":
            (accused if marks["c"][rest] == "S" else honest).append(int(rest))
        else:
            p, s, r = (int(x) for x in rest.split("."))
            literals.append((["in", p, r, s], marks["g"][rest] == 1))
    if len(accused) > len(case.scenes):
        return False
    ids = tuple(range(len(case.statements)))
    for culprits in case.candidates():
        if all(p in culprits for p in accused) and case.satisfiable(culprits, ids, literals, tuple(honest)):
            return True
    return False


def conflict(case, marks):
    """A smallest (by deletion) set of mark keys that cannot all be right, or [] when the marks are fine."""
    held = keys(marks)
    if consistent(case, marks, held):
        return []
    for key in list(held):
        trial = [k for k in held if k != key]
        if not consistent(case, marks, trial):
            held = trial
    return held


def clashes(case):
    """For Easy: the pairs of statements that cannot both be true, whoever did it."""
    out = {}
    n = len(case.statements)
    for i in range(n):
        for j in range(i + 1, n):
            literals = ((case.statements[i][1:], True), (case.statements[j][1:], True))
            if not any(case.satisfiable(c, (), literals) for c in case.candidates()):
                out.setdefault(i, []).append(j)
                out.setdefault(j, []).append(i)
    return out
