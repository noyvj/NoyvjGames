"""Each voice's rule on small hand-built rounds, the stamps, and the wording: every verdict names its rule and nothing talks down to anyone."""

import re

import assign
import info
import people
import rounds
import rules
import voices
from voices import VOICE_IDS

BANNED = ("deserving", "undeserving", "scrounger", "problem family", "the homeless", "benefit cheat", "burden", "lazy", "illegal", "handout", "sponger")


def home(hid, beds=1, step=False, rent=1, near=("school",)):
    return {"id": hid, "name": "Home " + hid, "beds": beds, "step": step, "rent": rent, "near": near}


def who(hid, beds=1, step=False, rent=1, anchor="school", need=1, months=5):
    return {"id": hid, "name": "Family " + hid, "beds": beds, "step": step, "rent": rent, "anchor": anchor, "need": need, "months": months}


def make(homes, households, held=(), chapter=0, spare=0):
    return {"chapter": chapter, "homes": homes, "households": households, "held": frozenset(held), "spare": spare}


def levels(round_, plan):
    return {v: rules.judge(round_, plan)["voices"][v][0] for v in VOICE_IDS}


def test_a_perfect_fit_pleases_everyone():
    round_ = make([home("a")], [who("x")])
    assert rules.judge(round_, {"a": "x"})["stamp"] == rules.COMMON
    assert set(levels(round_, {"a": "x"}).values()) == {rules.PLEASED}


def test_tenants_rules():
    round_ = make([home("a")], [who("x", need=3), who("y")])
    assert levels(round_, {"a": "y"})["tenants"] == rules.CONCERNED
    assert levels(make([home("a")], [who("x", beds=2)]), {"a": "x"})["tenants"] == rules.CONCERNED
    assert levels(make([home("a")], [who("x")]), {})["tenants"] == rules.CONCERNED          # an empty home while someone waits
    assert levels(make([home("a")], [who("x")], held=["a"]), {})["tenants"] == rules.PLEASED
    round_ = make([home("a")], [who("x", need=2), who("y")])
    assert levels(round_, {"a": "y"})["tenants"] == rules.MIXED


def test_access_rules():
    round_ = make([home("a", step=True), home("b")], [who("x", step=True), who("y")])
    assert levels(round_, {"b": "x", "a": "y"})["access"] == rules.CONCERNED
    assert levels(round_, {"a": "y"})["access"] == rules.CONCERNED
    assert levels(round_, {"a": "x", "b": "y"})["access"] == rules.PLEASED
    assert levels(round_, {"b": "y"})["access"] == rules.MIXED


def test_finance_rules_and_the_stricter_money_chapter():
    assert levels(make([home("a", rent=3)], [who("x", rent=1)]), {"a": "x"})["finance"] == rules.CONCERNED
    round_ = make([home("a"), home("b")], [who("x"), who("y")])
    assert levels(round_, {"a": "x"})["finance"] == rules.MIXED
    assert levels(dict(round_, chapter=3), {"a": "x"})["finance"] == rules.CONCERNED
    big = make([home("a", beds=3)], [who("x")])
    assert levels(big, {"a": "x"})["finance"] == rules.MIXED
    assert levels(dict(big, chapter=3, spare=1), {"a": "x"})["finance"] == rules.CONCERNED
    assert levels(dict(big, chapter=3, spare=2), {"a": "x"})["finance"] == rules.MIXED


def test_waiting_rules():
    round_ = make([home("a")], [who("x", months=20), who("y", months=5)])
    assert levels(round_, {"a": "y"})["landlords"] == rules.CONCERNED
    assert levels(round_, {"a": "x"})["landlords"] == rules.PLEASED
    short = make([home("a")], [who("x", months=9), who("y", months=5)])
    assert levels(short, {"a": "y"})["landlords"] == rules.MIXED
    tonight = make([home("a")], [who("x", months=20), who("y", months=5, need=3)])
    assert levels(tonight, {"a": "y"})["landlords"] == rules.PLEASED, "a place tonight may go first"


def test_neighbour_rules():
    round_ = make([home("a", near=("clinic",)), home("b", near=("market",))], [who("x"), who("y")])
    assert levels(round_, {"a": "x"})["neighbour"] == rules.MIXED
    assert levels(round_, {"a": "x", "b": "y"})["neighbour"] == rules.CONCERNED


def test_stamps():
    assert rules.stamp_of([2, 2, 2, 2, 2]) == rules.COMMON
    assert rules.stamp_of([2, 2, 2, 1, 1]) == rules.GOOD_FIT
    assert rules.stamp_of([2, 2, 1, 1, 1]) == rules.SETTLED
    assert rules.stamp_of([2, 2, 2, 2, 0]) == 0


def test_cleaning_a_saved_plan():
    round_ = rounds.BY_ID["r01"]
    first, second = round_["homes"][0]["id"], round_["homes"][1]["id"]
    person = round_["households"][0]["id"]
    assert rules.clean(round_, {first: person, second: person, "nowhere": person}) == {first: person}
    assert rules.clean(round_, [1]) == {} and rules.clean(round_, {first: 3}) == {}


def test_every_verdict_names_the_rule_that_decided_it():
    for rid in ("r02", "r09", "r15", "r21", "r27"):
        round_ = rounds.BY_ID[rid]
        for n, plan in enumerate(assign.all_assignments(round_)):
            if n % 7:
                continue
            for _level, reason in rules.judge(round_, plan)["voices"].values():
                assert re.search(r" Rule: [^.]+\.$", reason), reason
    for v in VOICE_IDS:
        assert voices.rule_text(v, 0) and voices.rule_text(v, 4) and voices.NAMES[v]


def test_wording_is_dignified():
    text = []
    for person in people.PEOPLE.values():
        text += [person["name"], person["who"], *person["lines"]]
    for v in VOICE_IDS:
        text += [voices.WHO[v], voices.rule_text(v, 4), *voices.NOTES[v]]
    text += [info.FRAMING, *info.HOW, *info.VOICES, *info.PLEDGE]
    for line in text:
        for word in BANNED:
            assert word not in line.lower(), (word, line)
