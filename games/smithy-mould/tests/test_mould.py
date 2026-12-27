"""Rising Air's own rules, and a proof by trying every set of holes at every turn that each answer is clean and uses the fewest."""

from itertools import combinations

import levels
import rules


def every_clean(level, holes_wanted):
    for turn in range(4):
        _, _, metal, faces = rules.turned(level, turn)
        drill = sorted(p for p in metal if rules.ceiling(metal, p) and p not in faces)
        for pour in drill:
            if rules.splashes(level, metal, pour):
                continue
            for rest in combinations([p for p in drill if p != pour], holes_wanted - 1):
                gaps, hungry = rules.trouble(level, turn, {pour, *rest})
                if not gaps and not hungry:
                    yield turn, pour, rest


def test_every_casting_comes_out_clean_and_no_fewer_holes_will_do():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            assert rules.solved(level, rules.answer(level, rules.start(level))), level["id"]
            assert rules.par(level) == level["vents"] >= 2, level["id"]
            for n in range(1, rules.par(level)):
                assert next(every_clean(level, n), None) is None, (level["id"], n)
            total += 1
    assert total == 20


def test_air_rises_and_slides_but_never_sinks():
    # a U: two arms joined at the bottom; the air in the second arm cannot go down and round
    metal = {(0, 0), (1, 0), (2, 0), (2, 1), (2, 2), (1, 2), (0, 2)}
    assert rules.filled(metal, {(0, 0)}) == metal - {(0, 2), (1, 2)}
    assert rules.filled(metal, {(0, 0), (0, 2)}) == metal
    assert rules.drop(metal, (0, 0)) == 2 and rules.ceiling(metal, (2, 1)) and not rules.ceiling(metal, (1, 0))


def test_drilling_casting_turning_and_refusals():
    level = {"id": "t", "shape": ["#.#", "###"], "faces": [], "drop": 0, "feed": False, "vents": 2, "turn": 0, "answer": [[0, 0], [0, 2]]}
    work = rules.start(level)
    assert rules.move(level, work, {"do": "cast"})[0] is None
    assert "splash" in rules.move(level, work, {"do": "drill", "r": 0, "c": 0})[1]
    level["drop"] = None
    one, _ = rules.move(level, work, {"do": "drill", "r": 0, "c": 0})
    assert one["pour"] == [0, 0] and work["pour"] is None
    assert "above" in rules.move(level, one, {"do": "drill", "r": 1, "c": 0})[1]
    assert "sand" in rules.move(level, one, {"do": "drill", "r": 0, "c": 1})[1]
    cast, message = rules.move(level, one, {"do": "cast"})
    assert cast["cast"] and "trapped" in message and not rules.solved(level, cast)
    two, _ = rules.move(level, cast, {"do": "drill", "r": 0, "c": 2})
    assert not two["cast"] and two["vents"] == [[0, 2]]
    done, message = rules.move(level, two, {"do": "cast"})
    assert rules.solved(level, done) and "clean" in message
    spun, _ = rules.move(level, done, {"do": "turn"})
    assert spun == {"turn": 1, "pour": None, "vents": [], "cast": False} and rules.turned(level, 1)[:2] == (3, 2)
    for bad in ({"do": "drill", "r": 9, "c": 9}, {"do": "drill", "r": "0", "c": 0}, {"do": "fill"}, {}):
        assert rules.move(level, work, bad)[0] is None, bad
    assert rules.clean(level, dict(done, pour=[1, 0])) is None and rules.clean(level, dict(work, cast=True)) is None


def _follow(level, work):
    """Do what the hint says, one step at a time, until the casting is clean."""
    for _ in range(20):
        if rules.solved(level, work):
            return True
        told = rules.hint(level, work)
        if told["marks"].get("turn"):
            request = {"do": "turn"}
        elif "cell" in told["marks"]:
            request = {"do": "drill", "r": told["marks"]["cell"][0], "c": told["marks"]["cell"][1]}
        else:
            request = {"do": "cast"}
        new, why = rules.move(level, work, request)
        assert new is not None, (level["id"], told["hint"], why)
        work = new
    return False


def test_the_hint_leads_to_a_clean_casting_even_when_the_pour_hole_is_on_a_planned_vent():
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            for spot in level["answer"][1:]:
                work = dict(rules.start(level), turn=level["turn"])
                drilled, _ = rules.move(level, work, {"do": "drill", "r": spot[0], "c": spot[1]})
                if drilled is not None:
                    assert _follow(level, drilled), (level["id"], spot)
            other = dict(rules.start(level), turn=(level["turn"] + 1) % 4)
            assert _follow(level, other), level["id"]
