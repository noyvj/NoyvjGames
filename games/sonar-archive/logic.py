"""Sonar Archive -- instruments and the reasoner. Every rule is a plain, sound step a player can follow, and no step ever guesses.

An instrument is a tuple: ("s", square) sounder, ("d", square) listening dish, ("r", row) or ("c", column) line sweep. Instrument squares
(sounders and dishes) float in open water, which is one of the printed rules.

`solve()` applies the rules until nothing more follows and records each square it settles with the reason, in order. The hint ladder reads
that list; the chart maker adds instruments until the list settles every square, so every chart has exactly one answer found by reasoning."""

import shapes


def bits(mask):
    while mask:
        low = mask & -mask
        yield low.bit_length() - 1
        mask ^= low


def count(mask):
    return bin(mask).count("1")


def distance(a, b, n):
    return abs(a % n - b % n) + abs(a // n - b // n)


_areas = {}


def area(inst, n):
    """The squares a counting instrument listens to (line or 3 x 3)."""
    key = (inst, n)
    if key not in _areas:
        kind, at = inst
        if kind == "r":
            mask = ((1 << n) - 1) << (at * n)
        elif kind == "c":
            mask = sum(1 << (y * n + at) for y in range(n))
        else:
            mask = shapes.grow(1 << at, n)
        _areas[key] = mask
    return _areas[key]


def rings(cell, r, n):
    """(squares closer than r steps, squares exactly r steps away)."""
    key = (cell, r, n)
    if key not in _areas:
        near = ring = 0
        for other in range(n * n):
            d = distance(cell, other, n)
            if d < r:
                near |= 1 << other
            elif d == r:
                ring |= 1 << other
        _areas[key] = (near, ring)
    return _areas[key]


def reading(inst, solution, n):
    """What the instrument says when the contacts cover `solution`."""
    if inst[0] == "s":
        return min(distance(inst[1], c, n) for c in bits(solution))
    return count(area(inst, n) & solution)


def fixed_water(instruments):
    mask = 0
    for kind, at in instruments:
        if kind in ("s", "d"):
            mask |= 1 << at
    return mask


class Solver:
    def __init__(self, n, names, readings):
        """`names` are the shape names of the contacts; `readings` is [(instrument, number)]."""
        self.n = n
        self.names = list(names)
        self.readings = list(readings)
        self.full = (1 << (n * n)) - 1
        self.echo = 0
        self.water = 0
        self.cands = [list(shapes.placements(name, n)) for name in names]
        self.steps = []          # (square, "echo"|"water", reason, instrument or contact index or None)

    @property
    def solved(self):
        return (self.echo | self.water) == self.full

    def _set(self, mask, value, why, ref=None):
        mask &= self.full & ~(self.echo | self.water)
        if not mask:
            return False
        for cell in bits(mask):
            self.steps.append((cell, value, why, ref))
        if value == "echo":
            self.echo |= mask
        else:
            self.water |= mask
        return True

    def _readings(self):
        n = self.n
        changed = False
        for i, (inst, number) in enumerate(self.readings):
            if inst[0] == "s":
                near, ring = rings(inst[1], number, n)
                changed |= self._set(near, "water", "near", i)
                open_ring = ring & ~self.water
                if not ring & self.echo and count(open_ring) == 1:
                    changed |= self._set(open_ring, "echo", "ring", i)
            else:
                here = area(inst, n)
                if count(here & self.echo) == number:
                    changed |= self._set(here, "water", "full", i)
                elif count(here & ~self.water) == number:
                    changed |= self._set(here, "echo", "fill", i)
        return changed

    def _possible(self, mask, halo):
        border = halo & ~mask
        if mask & self.water or border & self.echo:
            return False
        echo = self.echo | mask
        water = self.water | border
        for inst, number in self.readings:
            if inst[0] == "s":
                near, ring = rings(inst[1], number, self.n)
                if mask & near or not ring & ~water:
                    return False
            else:
                here = area(inst, self.n)
                if count(here & echo) > number or count(here & ~water) < number:
                    return False
        return True

    def _filter(self):
        changed = False
        for i, places in enumerate(self.cands):
            kept = [p for p in places if self._possible(*p)]
            if len(kept) != len(places):
                self.cands[i] = kept
                changed = True
        # a settled contact square that only one contact can reach belongs to that contact
        unions = [_union(places) for places in self.cands]
        for cell in bits(self.echo):
            bit = 1 << cell
            owners = [i for i, u in enumerate(unions) if u & bit]
            if len(owners) == 1:
                i = owners[0]
                kept = [p for p in self.cands[i] if p[0] & bit]
                if len(kept) != len(self.cands[i]):
                    self.cands[i] = kept
                    changed = True
        return changed

    def _squares(self):
        changed = False
        for i, places in enumerate(self.cands):
            if not places:
                continue
            every = self.full
            border = self.full
            for mask, halo in places:
                every &= mask
                border &= halo & ~mask
            changed |= self._set(every, "echo", "must", i)
            changed |= self._set(border, "water", "beside", i)
        reach = 0
        for places in self.cands:
            reach |= _union(places)
        changed |= self._set(self.full & ~reach, "water", "none")
        return changed

    def _room(self):
        """A place is out when it would leave some other contact with nowhere to go."""
        changed = False
        for i, places in enumerate(self.cands):
            others = [q for j, q in enumerate(self.cands) if j != i]
            kept = [p for p in places if all(any(not q[0] & p[1] for q in other) for other in others)]
            if len(kept) != len(places):
                self.cands[i] = kept
                changed = True
        return changed

    def solve(self):
        self._set(fixed_water(inst for inst, _v in self.readings), "water", "buoy")
        while not self.solved:
            if self._readings():
                continue
            narrowed = self._filter()
            if self._squares() or narrowed:
                continue
            if not self._room():
                break
        return self.solved


def _union(places):
    mask = 0
    for m, _h in places:
        mask |= m
    return mask


def places_left(n, names, readings, echo, water):
    """How many places each contact still has, going only by the player's marks and the readings already taken."""
    solver = Solver(n, names, readings)
    solver.echo, solver.water = echo, water | fixed_water(inst for inst, _v in readings)
    solver._filter()
    return [len(places) for places in solver.cands]


def all_answers(n, names, readings, limit=2):
    """Every layout that fits the readings, found by plain search (used by the tests to double-check the reasoner)."""
    water = fixed_water(inst for inst, _v in readings)
    for inst, number in readings:
        if inst[0] == "s":
            water |= rings(inst[1], number, n)[0]
    counted = [(area(inst, n), number) for inst, number in readings if inst[0] != "s"]
    options = [[p for p in shapes.placements(name, n) if not p[0] & water] for name in names]
    found = set()

    def walk(todo, used, halo):
        if len(found) >= limit:
            return
        if not todo:
            if all(reading(inst, used, n) == number for inst, number in readings):
                found.add(used)
            return
        free = [[p for p in options[i] if not p[0] & halo and all(count(here & (used | p[0])) <= k for here, k in counted)] for i in todo]
        reach = used
        for places in free:
            reach |= _union(places)
        if not all(free) or any(count(here & reach) < k for here, k in counted):
            return
        if any(inst[0] == "s" and not reach & rings(inst[1], number, n)[1] for inst, number in readings):
            return
        pick = min(range(len(todo)), key=lambda j: len(free[j]))
        for mask, border in free[pick]:
            walk(todo[:pick] + todo[pick + 1:], used | mask, halo | border)

    walk(list(range(len(names))), 0, 0)
    return sorted(found)
