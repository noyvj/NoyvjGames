"""Salvage Yard -- the order rules, and the proof that a job can always be finished.

`needs` is {part id: tuple of part ids that must be in first}; `follow` is a tuple of (a, b): b goes in straight after a.
A part is only accepted when no line breaks and, for the first of a "straight after" pair, its partner could go in right away, so a half-built
machine that obeys the rules can never be stuck. `prove` checks that by visiting every reachable state."""


def check(part, fitted, needs, follow):
    """None when `part` may go in now, else (reason, other part id)."""
    if part in fitted:
        return ("already", part)
    last = fitted[-1] if fitted else None
    for a, b in follow:
        if last == a and b not in fitted and part != b:
            return ("waiting", b)
    for need in needs[part]:
        if need not in fitted:
            return ("needs", need)
    for a, b in follow:
        if part == b and last != a:
            return ("after", a)
        if part == a:
            for need in needs[b]:
                if need != a and need not in fitted:
                    return ("partner", need)
    return None


def moves(fitted, needs, follow):
    return [p for p in needs if check(p, fitted, needs, follow) is None]


def prove(needs, follow):
    """(True, number of allowed orders) when no reachable state is stuck; else (False, 0). Bad input (unknown ids, chains) is False."""
    used = [p for pair in follow for p in pair]
    if len(set(used)) != len(used) or any(p not in needs for p in used) or any(n not in needs for p in needs for n in needs[p]):
        return False, 0
    seen = {}
    stuck = []

    def count(fitted):
        if len(fitted) == len(needs):
            return 1
        key = (frozenset(fitted), fitted[-1] if fitted else None)
        if key not in seen:
            options = moves(fitted, needs, follow)
            if not options:
                stuck.append(key)
                seen[key] = 0
            else:
                seen[key] = sum(count(fitted + [p]) for p in options)
        return seen[key]

    total = count([])
    return (False, 0) if stuck or not total else (True, total)


def solution(needs, follow, fitted=()):
    """One full order from `fitted` (which must already obey the rules)."""
    out = list(fitted)
    while len(out) < len(needs):
        out.append(moves(out, needs, follow)[0])
    return out
