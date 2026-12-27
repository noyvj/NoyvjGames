"""Sonar Archive -- making a chart: lay the contacts out so that none touch, then add instruments until the reasoner can settle every square,
then take away every instrument that is not needed. The same seed always makes the same chart."""

import logic
import shapes

KINDS_BY_ZONE = {1: ("s",), 2: ("s",), 3: ("s", "line"), 4: ("s", "line"), 5: ("s", "line", "d"), 6: ("s", "line", "d")}


def layout(rng, n, names, tries=400):
    """[mask per contact] with no two touching, or None."""
    for _attempt in range(tries):
        used = 0
        masks = []
        for name in names:
            free = [p for p in shapes.placements(name, n) if not p[0] & used]
            if not free:
                break
            mask, halo = free[rng.below(len(free))]
            masks.append(mask)
            used |= halo
        if len(masks) == len(names):
            return masks
    return None


def _pool(n, solution, kinds):
    out = {}
    water = [c for c in range(n * n) if not solution >> c & 1]
    for kind in kinds:
        if kind == "line":
            out[kind] = [("r", i) for i in range(n)] + [("c", i) for i in range(n)]
        else:
            out[kind] = [(kind, c) for c in water]
    return out


def _settled(n, names, instruments, solution):
    solver = logic.Solver(n, names, [(i, logic.reading(i, solution, n)) for i in instruments])
    solver.solve()
    return solver


def make(rng, n, names, kinds, choices=5):
    """(contact masks, instrument list). `kinds` are taken in turn, so a later zone really uses its new instruments."""
    while True:
        masks = layout(rng, n, names)
        if masks is None:
            raise ValueError("no room for %s on %d" % (names, n))
        solution = 0
        for mask in masks:
            solution |= mask
        pool = _pool(n, solution, kinds)
        chosen = []
        solver = _settled(n, names, chosen, solution)
        turn = 0
        while not solver.solved:
            kind = kinds[turn % len(kinds)]
            turn += 1
            options = [i for i in pool[kind] if i not in chosen]
            if not options:
                if all(not [i for i in pool[k] if i not in chosen] for k in kinds):
                    break
                continue
            picks = [options.pop(rng.below(len(options))) for _ in range(min(choices, len(options)))]
            best = None
            for inst in picks:
                trial = _settled(n, names, chosen + [inst], solution)
                score = logic.count(trial.echo | trial.water) * 100 - sum(len(c) for c in trial.cands)
                if best is None or score > best[0]:
                    best = (score, inst, trial)
            chosen.append(best[1])
            solver = best[2]
        if not solver.solved:
            continue
        for inst in rng.shuffle(list(chosen)):
            rest = [i for i in chosen if i != inst]
            if _settled(n, names, rest, solution).solved:
                chosen = rest
        return masks, sorted(chosen, key=lambda i: ("sdrc".index(i[0]), i[1]))
