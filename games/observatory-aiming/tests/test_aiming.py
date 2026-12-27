"""Dish Track's own rules: turning, the cable and the ridge, and that every pass is possible with the fewest turns it claims."""

import dish
import levels
import rules


def test_the_sky_wraps_and_has_a_top_and_bottom():
    level = {"start": [0, 0], "tracks": [[[0, 0]]], "windows": {}, "cable": 1, "ridge": [[1, 0]]}
    assert dish.step(level, (0, 0, 0), "L") == (7, 0, -1)
    assert isinstance(dish.step(level, (0, 0, 0), "D"), str) and isinstance(dish.step(level, (0, 3, 0), "U"), str)
    assert isinstance(dish.step(level, (7, 0, -1), "L"), str)          # the cable
    assert isinstance(dish.step(level, (0, 0, 0), "R"), str)           # the ridge


def brute(level):
    """Every reachable end state with its fewest turns, beat by beat: an independent check of dish.best."""
    states = {dish.start_state(level): 0}
    for beat in range(1, dish.beats(level) + 1):
        after = {}
        for state, cost in states.items():
            for way in dish.WAYS:
                new = dish.step(level, state, way)
                if isinstance(new, str) or not dish.caught(level, new, beat):
                    continue
                spent = cost + (way != "H")
                if spent < after.get(new, 99):
                    after[new] = spent
        states = after
    return min(states.values()) if states else None


def test_every_pass_is_possible_with_exactly_the_claimed_turns():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            assert brute(level) == level["par"] == dish.turns(level["answer"]), level["id"]
            assert rules.solved(level, {"plan": level["answer"]}) and str(dish.beats(level)) in level["windows"], level["id"]
            total += 1
    assert total == 20


def test_turning_cutting_and_refusals():
    level = rules.CHAPTERS[0]["levels"][0]
    work = rules.start(level)
    one, words = rules.move(level, work, {"do": "turn", "way": "H"})
    assert one == {"plan": "H"} and work == {"plan": ""} and words.startswith("Beat 1")
    assert rules.move(level, one, {"do": "cut", "beat": 0})[0] == {"plan": ""}
    for bad in ({"do": "turn", "way": "X"}, {"do": "turn", "way": "LR"}, {"do": "turn", "way": ["L"]}, {"do": "cut", "beat": 5}, {"do": "cut", "beat": True}):
        assert rules.move(level, one, bad)[0] is None, bad
    assert rules.clean(level, {"plan": "H" * 99}) is None and rules.clean(level, {"plan": "Z"}) is None


def test_following_the_suggestions_reaches_the_fewest_turns():
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            work = rules.start(level)
            for _ in range(dish.beats(level)):
                marks = rules.hint(level, work)["marks"]
                work, _ = rules.move(level, work, {"do": "turn", "way": marks["way"]})
            assert rules.solved(level, work) and rules.score(level, work) <= level["par"], level["id"]
