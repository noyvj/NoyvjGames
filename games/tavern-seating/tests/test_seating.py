"""The Long Table's own rules: the seating clues, moves, and a proof of every table's happiest seating."""

import levels
import rules
import seats


def test_every_table_is_solvable_and_its_par_is_the_true_best():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            assert seats.best_unmet(level) == level["par"], level["id"]
            home = level["home"]
            assert all(seats.holds(level, home, c) for c in level["musts"]) and seats.unmet(level, home, level["wishes"]) == level["par"]
            assert len({g["name"] for g in level["guests"]}) == len(level["guests"]) == seats.seat_count(level)
            assert rules.solved(level, rules.answer(level, rules.start(level)))
            total += 1
    assert total == 20


def test_the_table_shape():
    level = {"per_side": 3, "heads": True}
    assert seats.beside(level, 0, 1) and not seats.beside(level, 2, 3) and seats.across(level, 0, 3) and not seats.across(level, 0, 4)
    assert seats.beside(level, 6, 0) and seats.beside(level, 6, 3) and seats.beside(level, 7, 2) and not seats.beside(level, 6, 1)
    assert seats.at_place(level, 6, "hearth") and seats.at_place(level, 7, "door") and seats.at_place(level, 7, "head")
    assert seats.at_place(level, 0, "window") and seats.at_place(level, 3, "wall") and not seats.at_place(level, 6, "window")
    assert seats.seat_name(level, 7) == "the head by the door" and seats.seat_name(level, 4).startswith("the wall side")


def test_seating_swapping_and_refusals():
    level = rules.CHAPTERS[0]["levels"][0]
    work = rules.start(level)
    one, _ = rules.move(level, work, {"do": "put", "guest": 2, "seat": 0})
    assert one["seats"][0] == 2 and work["seats"][0] is None
    moved, _ = rules.move(level, one, {"do": "put", "guest": 2, "seat": 4})
    assert moved["seats"] == [None, None, None, None, 2, None]
    assert rules.move(level, one, {"do": "lift", "seat": 0})[0] == work
    for bad in ({"do": "put", "guest": 2, "seat": 0}, {"do": "put", "guest": 9, "seat": 0}, {"do": "put", "guest": 0, "seat": True},
                {"do": "lift", "seat": 1}, {"do": "dance", "seat": 0}):
        assert rules.move(level, one, bad)[0] is None, bad
    assert rules.clean(level, {"seats": [0, 0, None, None, None, None]}) is None
