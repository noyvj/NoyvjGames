"""The thirty rounds, each tried every possible way (tools/assign.py): there is always an accepted plan, most have Common Ground, the first idea does not
work, and everyone in the Case Book can be met."""

import functools
from pathlib import Path

import assign
import homes
import people
import pytest
import rounds
import rules
from voices import VOICE_IDS

survey = functools.lru_cache(maxsize=None)(lambda rid: assign.survey(rounds.BY_ID[rid]))      # every plan of a round, tried once
LIMITS = (3, 6, 25, 35, 120)          # most accepted plans a round of each chapter may have


def test_there_are_five_chapters_of_six():
    assert rounds.TOTAL == 30 and len(rounds.CHAPTERS) == 5
    assert all(len(c["rounds"]) == 6 for c in rounds.CHAPTERS)
    assert [len(c["rounds"][0]["homes"]) for c in rounds.CHAPTERS] == [3, 3, 4, 4, 5]
    assert [len(c["rounds"][0]["households"]) for c in rounds.CHAPTERS] == [3, 5, 6, 7, 8]
    assert len({r["name"] for r in rounds.BY_ID.values()}) == 30


@pytest.mark.parametrize("rid", rounds.ORDER)
def test_every_round_is_proved(rid):
    round_ = rounds.BY_ID[rid]
    info = survey(rid)
    assert len({h["id"] for h in round_["homes"]}) == len(round_["homes"])
    assert len({h["id"] for h in round_["households"]}) == len(round_["households"])
    accepted = sum(info["by_stamp"][1:])
    assert 1 <= accepted <= LIMITS[round_["chapter"]], info["by_stamp"]
    assert accepted * 3 <= info["total"]
    best = rules.judge(round_, round_["best"])["stamp"]
    assert best == max(s for s in (1, 2, 3) if info["by_stamp"][s]) >= rules.GOOD_FIT
    assert rules.clean(round_, round_["best"]) == round_["best"]


def test_most_rounds_have_common_ground_and_the_first_small_street_has_it_everywhere():
    common = [rid for rid in rounds.ORDER if survey(rid)["by_stamp"][3]]
    assert len(common) >= 21                               # the plan asks for at least 70 percent
    assert all(r["id"] in common for r in rounds.CHAPTERS[0]["rounds"])


def test_the_first_idea_does_not_work_in_starred_rounds():
    starred = [r for r in rounds.BY_ID.values() if r["star"]]
    assert len(starred) == 29
    for round_ in starred:
        assert rules.judge(round_, rules.obvious(round_))["stamp"] == 0, round_["name"]


def test_no_home_is_a_dead_end_and_the_best_plan_fills_them():
    for round_ in rounds.BY_ID.values():
        assert all(any(rules.can_take(x, h) for h in round_["households"]) for x in round_["homes"]), round_["name"]
        assert len(round_["best"]) >= len(round_["homes"]) - len(round_["held"]), round_["name"]


def test_doing_nothing_is_never_accepted():
    for round_ in rounds.BY_ID.values():
        assert rules.judge(round_, {})["stamp"] == 0, round_["name"]


def test_every_household_and_board_member_can_be_reached():
    housed = set()
    pleased = set()
    for rid in rounds.ORDER:
        housed |= survey(rid)["housed"]
        result = rules.judge(rounds.BY_ID[rid], rounds.BY_ID[rid]["best"])
        pleased |= {v for v in VOICE_IDS if result["voices"][v][0] == rules.PLEASED}
    assert housed == set(people.IDS) and len(people.IDS) == 24
    assert pleased == set(VOICE_IDS)
    used = {h["id"] for r in rounds.BY_ID.values() for h in r["households"]}
    assert used == set(people.IDS)


def test_the_money_chapter_limit_really_matters():
    for round_ in rounds.CHAPTERS[3]["rounds"]:
        loose = dict(round_, spare=99)
        assert any(rules.judge(loose, a)["stamp"] and not rules.judge(round_, a)["stamp"] for a in assign.all_assignments(round_)), round_["name"]


def test_access_first_has_level_homes_to_spend():
    for round_ in rounds.CHAPTERS[2]["rounds"]:
        assert sum(h["step"] for h in round_["households"]) >= 2 and sum(h["step"] for h in round_["homes"]) >= 2


def test_the_engine_uses_no_clock_and_no_luck():
    folder = Path(rounds.__file__).parent
    for path in folder.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        for banned in ("import random", "import time", "import datetime", "from random", "from datetime", "Math.random"):
            assert banned not in text, (path.name, banned)


def test_homes_and_households_are_complete():
    assert len(homes.HOMES) == 18
    for person in people.PEOPLE.values():
        assert len(person["lines"]) == 3 and person["anchor"] in people.PLACES and 1 <= person["rent"] <= 3
