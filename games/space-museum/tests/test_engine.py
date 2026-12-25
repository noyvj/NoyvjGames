"""The catalogue, the brief checks, the layout rules, and the proof that every brief can be met with no progress anywhere else."""

import random

import pytest

import brief_solver
import briefs
import catalogue
import layout
import rooms
import solver


def test_the_museum_set_is_24_starters_and_40_finds_with_clean_tags():
    assert len(catalogue.STARTER_IDS) == 24 and len(catalogue.FIND_IDS) == 40
    assert len(catalogue.MUSEUM) == 64
    names = [o["name"] for o in catalogue.MUSEUM.values()]
    assert len(set(names)) == len(names)
    for obj in catalogue.MUSEUM.values():
        assert obj["theme"] in catalogue.THEMES and obj["size"] in catalogue.SIZES and obj["era"] in catalogue.ERAS
        assert obj["shape"] in catalogue.SHAPES and obj["line"].endswith(".") and obj["game"] == ""
    starters = [catalogue.MUSEUM[i] for i in catalogue.STARTER_IDS]
    assert len({(o["theme"], o["size"]) for o in starters}) == 24, "every theme in every size"
    assert len({o["source"] for o in starters}) == 8


@pytest.mark.parametrize("job_id", sorted(rooms.JOBS))
def test_every_brief_and_arrangement_can_be_met_from_the_starter_set_alone(job_id):
    assert brief_solver.prove(job_id) is not None


def test_no_brief_needs_a_particular_object():
    """Take any one starter object away: every job can still be met (with the finds that exist)."""
    pool = [catalogue.MUSEUM[i] for i in catalogue.STARTER_IDS + catalogue.FIND_IDS]
    for gone in catalogue.STARTER_IDS:
        rest = [o for o in pool if o["id"] != gone]
        for job_id, room, _kind, _text, clauses, _note in rooms.jobs():
            assert solver.solve(room["slots"], clauses, rest) is not None, (gone, job_id)


def test_the_checks_do_not_depend_on_the_order_objects_were_picked():
    rng = random.Random(3)
    pool = list(catalogue.MUSEUM.values())
    for _job_id, room, _kind, _text, clauses, _note in rooms.jobs():
        for _ in range(20):
            chosen = rng.sample(pool, len(room["slots"]))
            placed = [(kind, obj) for kind, obj in zip(room["slots"], chosen)]
            first = briefs.check(clauses, placed)
            again = briefs.check(clauses, placed)
            assert first == again
            same_kind_swapped = {}
            for kind, obj in placed:
                same_kind_swapped.setdefault(kind, []).append(obj)
            swapped = [(kind, same_kind_swapped[kind].pop()) for kind, _ in placed]
            if not any(c[0] == "rising" for c in clauses):
                assert [c["met"] for c in briefs.check(clauses, swapped)] == [c["met"] for c in first]


def test_each_clause_kind_counts_as_written():
    obj = catalogue.MUSEUM
    sea = [("s", obj["m.s07"]), ("s", obj["m.s08"]), ("s", obj["m.s09"])]      # small, medium, large
    assert briefs.evaluate(("count", 3, {"theme": "Sea"}, None), sea) == (True, 3, 3)
    assert briefs.evaluate(("count", 4, {"theme": "Sea"}, None), sea) == (False, 3, 4)
    assert briefs.evaluate(("rising", "s", 3), sea)[0]
    assert not briefs.evaluate(("rising", "s", 3), list(reversed(sea)))[0]
    assert briefs.evaluate(("distinct", "size", 3, None), sea)[0]
    assert briefs.evaluate(("same", "theme", 2, "s"), sea)[0]
    assert briefs.evaluate(("only", "s", "theme", ("Sea",)), sea)[0]
    assert not briefs.evaluate(("only", None, "size", ("small",)), sea)[0]
    assert briefs.evaluate(("match", "s", "theme"), sea)[0]
    assert not briefs.evaluate(("match", "s", "size"), sea)[0]
    assert not briefs.met((("fill", "p", 1),), []), "an empty room meets nothing"
    for clause in (c for _i, _r, _k, _t, cs, _n in rooms.jobs() for c in cs):
        assert briefs.describe(clause)


def test_placing_moving_swapping_and_removing():
    plan = {}
    layout.place(plan, "m.s01", "r01", "1")
    layout.place(plan, "m.s02", "r01", "2")
    layout.place(plan, "m.s01", "r01", "2")                    # moving onto a full slot swaps
    assert plan == {"r01": {"1": "m.s02", "2": "m.s01"}}
    layout.place(plan, "m.s03", "r01", "1")                    # from the tray onto a full slot sends the old one back
    assert layout.where(plan, "m.s02") is None
    layout.place(plan, "m.s03", "r02", "4")
    assert layout.where(plan, "m.s03") == ("r02", "4")
    assert layout.remove(plan, "m.s03") == ("r02", "4")
    assert plan == {"r01": {"2": "m.s01"}}


def test_a_tampered_layout_is_repaired():
    data = {"r01": {"1": "m.s01", "2": "m.s01", "3": "not-an-id", "4": "m.f99", "9": "m.s02"}, "r99": {"1": "m.s03"},
            "r02": {"01": "m.s04", "2": "s.sol.gone_one", "3": 7}, "r03": "nonsense"}
    assert layout.clean(data) == {"r01": {"1": "m.s01"}, "r02": {"2": "s.sol.gone_one"}}
    assert layout.clean(None) == {}
