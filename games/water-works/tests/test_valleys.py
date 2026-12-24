"""The plan's promises for all 36 valleys, proved by trying every legal plan (tools/plans.py)."""

import pytest

import model
import people
import plans
import valleys
import voices

SURVEYS = {}


def survey(valley):
    if valley["id"] not in SURVEYS:
        SURVEYS[valley["id"]] = plans.survey(valley)
    return SURVEYS[valley["id"]]


def test_there_are_36_valleys_in_five_chapters():
    assert [len(c["valleys"]) for c in valleys.CHAPTERS] == [7, 8, 7, 7, 7]
    assert len(valleys.BY_ID) == valleys.TOTAL == 36 and len({v["name"] for v in valleys.ALL}) == 36
    for number, chapter in enumerate(valleys.CHAPTERS):
        for v in chapter["valleys"]:
            assert v["chapter"] == number


@pytest.mark.parametrize("valley", valleys.ALL, ids=valleys.ORDER)
def test_a_fair_share_plan_exists_and_there_are_not_too_many(valley):
    found = survey(valley)
    assert 1 <= found["fair"] <= 40


@pytest.mark.parametrize("valley", valleys.ALL, ids=valleys.ORDER)
def test_the_stored_plans_are_the_cheapest(valley):
    found = survey(valley)
    assert valley["common"] == found["common"] and valley["fair"] == found["fair_plan"]
    assert model.judge(valley, valley["common"])["stamp"] >= model.COMMON
    assert model.judge(valley, valley["fair"])["stamp"] == model.FAIR


@pytest.mark.parametrize("valley", valleys.ALL, ids=valleys.ORDER)
def test_the_trade_off_is_real(valley):
    """A plan that gives the town everything exists and leaves another voice Troubled; the empty map is never already Settled."""
    assert survey(valley)["lopsided"] is not None
    assert model.judge(valley, {"buy": [], "dials": {}})["stamp"] == model.NOTHING


def test_the_voices_grow_chapter_by_chapter():
    wanted = (("town",), ("town", "farm"), ("town", "farm", "wild"), ("town", "farm", "wild", "down"), ("town", "farm", "wild", "down"))
    for number, chapter in enumerate(valleys.CHAPTERS):
        for v in chapter["valleys"]:
            assert tuple(model.voices(v)) == wanted[number] + ("clerk",)


def test_dry_years_halve_the_spring_only_in_the_last_chapter():
    for v in valleys.ALL:
        assert v["dry"] < v["supply"]
        if v["chapter"] == 4:
            assert v["dry"] == v["supply"] // 2 and any(p[1] == "reservoir" for p in v["parts"])
            assert "res" in v["common"]["buy"]


def test_valleys_are_built_soundly():
    for v in valleys.ALL:
        assert set(v["next"]) == {n for n in v["order"] if n != "end"}
        for node, onward in v["next"].items():
            assert v["order"].index(onward) > v["order"].index(node), "water only ever goes forward"
        ids = [c[0] for c in v["channels"]] + [p[0] for p in v["parts"]]
        assert len(ids) == len(set(ids))
        for _cid, start, to, cap, price in v["channels"]:
            assert start in v["order"] and cap > 0 and price > 0
            if to in v["order"]:
                assert v["order"].index(to) > v["order"].index(start)


def test_every_valley_has_a_person_whose_voice_is_there():
    for valley, (name, does, voice) in zip(valleys.ALL, people.PEOPLE):
        assert voice in model.voices(valley), (valley["id"], name)
    assert len({p[0] for p in people.PEOPLE}) == 36


def test_cheap_and_fair_and_both_years_can_be_earned():
    assert any(survey(v)["cheap"] for v in valleys.ALL)
    assert any(survey(v)["both"] for v in valleys.CHAPTERS[4]["valleys"])


def test_every_judging_rule_is_written_out_with_its_numbers():
    for v in valleys.ALL:
        for voice in model.voices(v):
            words = voices.rule(v, voice)
            if voice == "clerk":
                assert str(v["budget"]) in words and str(v["budget"] - model.spare(v["budget"])) in words and str(model.limit(v["budget"])) in words
            else:
                assert "%d unit" % v["needs"][voice] in words and str(model.near(v["needs"][voice])) in words, (v["id"], voice)
