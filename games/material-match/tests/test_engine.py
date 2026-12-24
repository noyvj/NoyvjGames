"""The checker: rules, rankings and pair rules give the same verdict for the same pick, every time."""

import briefs
import check
import materials
import rules


def test_a_figure_given_as_a_range_only_passes_when_all_of_it_passes():
    assert materials.value("brass", "stiffness") == (102, 125)
    assert rules.passes("brass", rules.at_least("stiffness", 100))
    assert not rules.passes("brass", rules.at_least("stiffness", 110))
    assert not rules.passes("brass", rules.at_most("stiffness", 110))


def test_no_listed_figure_means_no_promise():
    assert materials.value("cork", "stiffness") is None
    for rule in (rules.at_least("stiffness", 0), rules.at_most("stiffness", 10 ** 9)):
        assert not rules.passes("cork", rule)
    assert "No listed figure" in rules.reason("cork", rules.at_least("stiffness", 1))


def test_flags_only_pass_when_a_source_said_so():
    assert rules.passes("glass", rules.CLEAR) and not rules.passes("aluminium", rules.CLEAR)
    assert rules.passes("rubber", rules.INSULATOR) and not rules.passes("granite", rules.INSULATOR)
    assert "conducts electricity" in rules.reason("copper", rules.INSULATOR)


def test_a_wrong_pick_names_the_failing_property_and_clears_nothing():
    brief = briefs.BY_ID["t1"]
    result = check.judge(brief, {"head": "aluminium"})
    assert not result["cleared"]
    failed = [line["text"] for line in result["parts"][0]["lines"] if not line["ok"]]
    assert len(failed) == 2 and "2,712" in failed[0] and "2.75" in failed[1]


def test_an_empty_part_or_an_unknown_material_never_clears():
    brief = briefs.BY_ID["t8"]
    for picks in ({}, {"jaw": "stainless"}, {"jaw": "stainless", "grip": "moon-rock"}):
        assert not check.judge(brief, picks)["cleared"]


def test_the_ranked_brief_wants_the_winner_and_says_so_without_naming_it():
    brief = briefs.BY_ID["t3"]
    result = check.judge(brief, {"blade": "tungsten"})
    assert not result["cleared"]
    last = result["parts"][0]["lines"][-1]["text"]
    assert "another one beats it" in last and "Titanium" not in last
    assert check.judge(brief, {"blade": "titanium"})["cleared"]


def test_pair_rules():
    brief = briefs.BY_ID["t8"]
    assert check.judge(brief, {"jaw": "stainless", "grip": "rubber"})["cleared"]
    assert not check.pair_passes(("differ", "stiffness", 5), ("steel", "stainless"))
    assert check.pair_passes(("differ", "stiffness", 5), ("rubber", "steel"))
    assert not check.pair_passes(("one_conductor",), ("copper", "steel"))
    assert check.pair_passes(("one_conductor",), ("copper", "oak"))
    assert not check.pair_passes(("families",), ("copper", "steel"))


def test_the_same_pick_always_gets_the_same_verdict():
    for brief in briefs.ALL:
        assert check.judge(brief, brief["answer"]) == check.judge(brief, dict(brief["answer"]))
