"""The light and the five landmark rules on a small valley made by hand."""

import pytest
import terrain

# 7 x 7, gate at (3, 5) = 38; landmarks along the second row
VALLEY = {"n": 7, "gate": 38, "lanterns": 4, "ground": "." * 38 + "G" + "." * 10, "marks": []}


def at(x, y):
    return y * 7 + x


def shows(rule, lamps, *cells):
    return terrain.seen_by_rule(VALLEY, lamps, {"rule": rule, "cells": list(cells)})


def test_the_gate_and_each_lantern_light_three_by_three():
    assert bin(terrain.lit(VALLEY, [])).count("1") == 9
    assert bin(terrain.lit(VALLEY, [at(1, 1)])).count("1") == 18
    assert terrain.block(0, 7) == terrain.mask_of([0, 1, 7, 8])


def test_plain_needs_light():
    assert not shows("plain", [], at(1, 1)) and shows("plain", [at(2, 2)], at(1, 1))


def test_tall_needs_two_lights_and_the_gate_counts():
    assert not shows("tall", [at(1, 2)], at(1, 1))
    assert shows("tall", [at(1, 2), at(2, 1)], at(1, 1))
    assert shows("tall", [at(3, 3)], at(3, 4)), "the gate is one of the two"


def test_wide_needs_the_whole_ring_at_once():
    assert shows("wide", [at(1, 1)], at(1, 1))
    assert not shows("wide", [at(0, 1)], at(1, 1))
    assert shows("wide", [at(0, 1), at(2, 1)], at(1, 1))


def test_twins_need_both_at_once():
    assert not shows("twin", [at(1, 1)], at(1, 1), at(4, 1))
    assert shows("twin", [at(1, 1), at(4, 1)], at(1, 1), at(4, 1))


def test_faint_shows_dark_between_two_lit_sides():
    mark = at(3, 1)
    assert not shows("faint", [at(1, 1)], mark), "one side only"
    assert shows("faint", [at(1, 1), at(5, 1)], mark)
    assert not shows("faint", [at(1, 1), at(5, 1), at(3, 1)], mark), "light on it drowns it"


@pytest.mark.parametrize("cell,words", [(at(3, 0), "north"), (at(6, 5), "east"), (at(0, 2), "north-west"), (at(2, 0), "north")])
def test_compass_words(cell, words):
    assert terrain.compass(VALLEY, cell)[0] == words


def test_a_path_goes_round_what_cannot_be_walked():
    ground = list(VALLEY["ground"])
    for x in range(6):
        ground[at(x, 3)] = "~"
    valley = dict(VALLEY, ground="".join(ground))
    way = terrain.path(valley, at(0, 0))
    assert way[0] == 38 and way[-1] == at(0, 0) and at(6, 3) in way
    assert all(b in terrain.around(a, 7) for a, b in zip(way, way[1:]))
