"""Fogwalk -- builds a valley from a number. The same text always builds the same valley.

A valley is kept only when every landmark has a final set of at most two lantern squares that satisfies its rule, all reachable from the gate."""

import seed as seeds
import terrain

LANTERNS = 4


def finals(valley, mark):
    """The fewest lantern squares (none, one or two) that show a landmark, nearest the gate first. None when there are none."""
    if terrain.seen_by_rule(valley, (), mark):
        return ()
    spots = sorted(terrain.bits(terrain.reach(valley)), key=lambda c: (len(terrain.path(valley, c)), c))
    n = valley["n"]
    near = 0
    for c in mark["cells"]:
        for d in terrain.bits(terrain.block(c, n)):
            near |= terrain.block(d, n)
            for e in terrain.bits(terrain.block(d, n)):
                near |= terrain.block(e, n)
    spots = [c for c in spots if near >> c & 1]
    for c in spots:
        if terrain.seen_by_rule(valley, (c,), mark):
            return (c,)
    for i, a in enumerate(spots):
        for b in spots[i + 1:]:
            if terrain.seen_by_rule(valley, (a, b), mark):
                return (a, b)
    return None


def _ground(rng, n, gate):
    ground = ["," if rng.chance(0.22) else "." for _ in range(n * n)]

    def clump(letter, seeds_count, size):
        for _ in range(seeds_count):
            c = rng.below(n * n)
            for _ in range(size):
                ground[c] = letter
                c = rng.choice(terrain.around(c, n))

    clump("~", 1 + n // 8, 2 + n - 7)
    clump("^", 2, 2)
    clump("T", 3, 1 + n // 3)
    for c in terrain.bits(terrain.block(gate, n)):
        ground[c] = "."
    ground[gate] = "G"
    return ground


def _twin(rng, n, cell, taken, gate):
    """A second square two or three steps from the first, in a straight line."""
    x, y = cell % n, cell // n
    choices = []
    for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2), (3, 0), (0, 3)):
        xx, yy = x + dx, y + dy
        if 1 <= xx < n - 1 and 0 <= yy < n - 1 and yy * n + xx not in taken and terrain.compass({"n": n, "gate": gate}, yy * n + xx)[1] >= 3:
            choices.append(yy * n + xx)
    return rng.choice(choices) if choices else None


def _place(rng, n, gate, ids, rules):
    marks, taken = [], []
    for lid, rule in zip(ids, rules):
        for _ in range(60):
            x, y = 1 + rng.below(n - 2), rng.below(n - 2) + (1 if rule in ("wide", "faint") else 0)
            cell = y * n + x
            if terrain.compass({"n": n, "gate": gate}, cell)[1] < 3 or any(terrain.block(cell, n) >> t & 1 for t in taken):
                continue
            cells = [cell]
            if rule == "twin":
                other = _twin(rng, n, cell, taken, gate)
                if other is None or any(terrain.block(other, n) >> t & 1 for t in taken):
                    continue
                cells.append(other)
            marks.append({"id": lid, "rule": rule, "cells": cells})
            taken += cells
            break
        else:
            return None
    return marks


def make(text, n, ids, rules):
    """A valley for the seed text: {"n", "gate", "lanterns", "ground", "marks"}."""
    rng = seeds.Rng("FOGWALK-" + str(text))
    gate = (n - 2) * n + n // 2
    for _ in range(600):
        ground = _ground(rng, n, gate)
        marks = _place(rng, n, gate, ids, rules)
        if marks is None:
            continue
        for mark in marks:
            for c in mark["cells"]:
                ground[c] = "."
        valley = {"n": n, "gate": gate, "lanterns": LANTERNS, "ground": "".join(ground), "marks": marks}
        walk = terrain.reach(valley)
        lost = [c for c in terrain.bits(terrain.standable(valley)) if not walk >> c & 1]
        if len(lost) > n:
            continue
        for c in lost:                      # ground nobody can walk to is woods: it reads better
            ground[c] = "T"
        valley["ground"] = "".join(ground)
        if bin(terrain.mappable(valley)).count("1") < n * n - 2 * n:
            continue
        if all(finals(valley, m) is not None for m in marks):
            return valley
    raise ValueError("no valley for %s" % text)
