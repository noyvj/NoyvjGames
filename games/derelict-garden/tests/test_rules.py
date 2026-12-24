"""The need model on small hand-made boards."""

import rules


def board(size=4, hull=(), beds=None, plots=(), pots=(), kit=None):
    beds = beds or {}
    return {"size": size, "hull": set(hull), "beds": beds, "plots": set(plots), "pots": tuple(pots),
            "plants": tuple(beds[c] for c in sorted(beds)) + tuple(pots), "kit": kit or {"lamp": 2}}


def met(b, placed, needs, cell):
    return rules.needs_met(b, placed, needs, cell)


def test_lamp_light_goes_two_squares_straight_and_stops_at_hull():
    b = board(size=5, hull=(7,))
    assert set(rules.light_line(b, 12)) == {11, 10, 13, 14, 17, 22}        # up is hull, so neither 7 nor 2
    assert met(b, {10: "lamp"}, ("L",), 12) == [True]
    assert met(b, {2: "lamp"}, ("L",), 12) == [False]
    assert met(b, {6: "lamp"}, ("L",), 12) == [False]                      # diagonal


def test_water_and_soil_are_beside_and_air_is_the_row_or_column():
    b = board()
    assert met(b, {4: "pipe", 1: "soil"}, ("W", "S"), 0) == [True, True]
    assert met(b, {5: "pipe", 2: "soil"}, ("W", "S"), 0) == [False, False]
    assert met(b, {3: "vent"}, ("A",), 0) == [True]
    assert met(b, {12: "vent"}, ("A",), 0) == [True]
    assert met(b, {5: "vent"}, ("A",), 0) == [False]


def test_shade_needs_a_panel_beside_and_no_lamplight():
    b = board()
    assert met(b, {1: "shade"}, ("D",), 0) == [True]
    assert met(b, {1: "shade", 8: "lamp"}, ("D",), 0) == [False]
    assert met(b, {}, ("D",), 0) == [False]


def test_neighbour_needs():
    b = board(beds={0: "tomato"}, plots=(1, 6), pots=("nasturtium", "onion"))
    assert met(b, {1: "pot:nasturtium"}, ("N:tomato",), 1) == [True]
    assert met(b, {}, ("N:tomato",), 6) == [False]
    assert met(b, {1: "pot:nasturtium"}, ("Y:pea",), 1) == [True]
    assert met(b, {}, ("Y:pea",), None) == [False]


def test_stages_and_the_tray():
    assert rules.stage_of([False]) == 0 and rules.stage_of([True]) == 3
    assert rules.stage_of([True, False]) == 1 and rules.stage_of([True, True]) == 3
    assert rules.stage_of([True, True, False]) == 2 and rules.stage_of([True, True, True]) == 3
    b = board(plots=(5,), pots=("onion",), kit={"lamp": 1})
    assert rules.stock(b) == {"lamp": 1, "pot:onion": 1}
    assert rules.left_in_tray(b, {0: "lamp"}) == {"lamp": 0, "pot:onion": 1}
    assert rules.accepts(b, 5, "pot:onion") and not rules.accepts(b, 5, "lamp")
    assert rules.accepts(b, 0, "lamp") and not rules.accepts(b, 0, "pot:onion")
