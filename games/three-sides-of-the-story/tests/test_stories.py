"""The content proofs: every scene, choice and ending of all four threads is reachable, the facts agree everywhere, each person's flaw makes things
worse for somebody else, and the words stay gentle."""

import re
from pathlib import Path

import pytest

import events
import notebook
from events_week import EVENTS
from graph import said
from ledger import ledger
from reach import explore, unused
from story import STORIES, THREADS, VIEWS

GAME_DIR = Path(__file__).resolve().parent.parent
FOUND = {t: explore(STORIES[t]) for t in THREADS}
ALL_SCENES = [s for t in THREADS for s in STORIES[t]["scenes"].values()]
BANNED = {"blood", "gore", "corpse", "suicide", "kill", "killed", "murder", "scream", "dead", "die", "died", "death", "dies", "dying"}


def test_the_size_is_the_planned_size():
    assert [len(STORIES[t]["scenes"]) for t in THREADS] == [14, 14, 14, 8]
    assert [len(STORIES[t]["endings"]) for t in THREADS] == [3, 3, 3, 3]
    assert sum(len(s["choices"]) for s in ALL_SCENES) >= 120
    for t in VIEWS:
        assert sorted(s["day"] for s in STORIES[t]["scenes"].values()) == sorted(list(range(1, 8)) * 2)


@pytest.mark.parametrize("thread", THREADS)
def test_every_scene_choice_and_ending_is_reachable_and_nothing_is_a_dead_end(thread):
    story, found = STORIES[thread], FOUND[thread]
    assert found["scenes"] == sorted(story["scenes"])
    assert found["endings"] == sorted(story["endings"])
    assert found["dead"] == [] and unused(story, found) == []


@pytest.mark.parametrize("thread", THREADS)
def test_choices_only_ask_about_things_this_thread_can_reach(thread):
    for s in STORIES[thread]["scenes"].values():
        assert 2 <= len(s["choices"]) <= 4, s["id"]
        assert any(c["needs"] is None for c in s["choices"]), s["id"] + " could lock every choice"
        for c in s["choices"]:
            if c["needs"] and c["needs"][0] != "flag":
                assert c["needs"][1] in ("trust", "fairness"), s["id"]


def test_the_facts_agree_across_all_the_threads():
    facts, clashes = ledger(ALL_SCENES)
    assert clashes == []
    assert facts["reservoir-day-1"] == 31 and facts["pump-fails-day"] == 3 and facts["rumour-from"] == "rosa"
    text = " ".join(line[1] for s in ALL_SCENES for line in s["lines"])
    assert not re.search(r"\d+ percent", text), "only the day-one bulletin names a percentage"


def test_each_person_makes_things_worse_for_somebody_else_at_least_once():
    for t in VIEWS:
        harms = [c["harms"] for s in STORIES[t]["scenes"].values() for c in s["choices"] if c["harms"]]
        assert harms and all(h in VIEWS and h != t for h in harms), t


def test_the_ten_events_happen_on_the_same_day_in_all_three_threads():
    assert len(EVENTS) == 10
    for t in VIEWS:
        seen = [(s["event"], s["day"]) for s in STORIES[t]["scenes"].values() if s["event"]]
        assert sorted(seen) == sorted((e, EVENTS[e]["day"]) for e in EVENTS), t
    assert not [s for s in STORIES["council"]["scenes"].values() if s["event"]]
    for e in EVENTS:
        assert set(EVENTS[e]["told"]) == set(VIEWS)
        assert all(events.news(e, level) for level in ("high", "middle", "low"))
    assert [events.bucket(r) for r in (31, 30, 29, 27, 26)] == ["high", "high", "middle", "middle", "low"]


def test_every_conditional_line_names_a_flag_that_can_happen():
    real = {"%s:%s" % (t, c["flag"]) for t in THREADS for s in STORIES[t]["scenes"].values() for c in s["choices"] if c["flag"]}
    for s in ALL_SCENES:
        for line in s["lines"]:
            if len(line) == 3:
                assert line[2].lstrip("!") in real, (s["id"], line[2])
        assert any(said(line, set()) for line in s["lines"]), s["id"] + " could be silent"


def test_every_notebook_entry_is_met_somewhere():
    assert len(notebook.ENTRIES) == 24
    met = {n for s in ALL_SCENES for n in s["notes"]}
    assert met == set(notebook.ENTRIES)


def test_the_words_stay_gentle():
    words = []
    for s in ALL_SCENES:
        words += [line[1] for line in s["lines"]] + [c["say"] for c in s["choices"]]
    for t in THREADS:
        words += [p for e in STORIES[t]["endings"].values() for p in e["text"]]
    for e in EVENTS.values():
        words += [e["high"], e["middle"], e["low"]] + [e["told"][t][1] for t in VIEWS]
    for text in words:
        assert not BANNED & set(re.findall(r"[a-z']+", text.lower())), text


def test_the_engine_uses_no_clock_and_no_luck():
    for path in GAME_DIR.glob("*.py"):
        source = path.read_text(encoding="utf-8")
        for bad in ("import random", "import time", "datetime"):
            assert bad not in source, path.name
