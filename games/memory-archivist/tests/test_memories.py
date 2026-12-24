"""Every memory is proved fair: exactly one order obeys its clues, and reasoning alone (no guessing) finds it."""

import re

import pytest

import memories
import rules

ALL = [rules.Memory(memories.BY_ID[i]) for i in memories.ORDER]
IDS = [m.id for m in ALL]
BANNED = re.compile(r"\b(die|dies|died|dying|death|dead|kill\w*|suicid\w*|crazy|insane|mad|psycho\w*|blood\w*|weapon|gun|poison\w*|hanged|drown\w*|grave|funeral)\b", re.I)


@pytest.mark.parametrize("memory", ALL, ids=IDS)
def test_exactly_one_order_obeys_the_clues_and_it_is_the_written_one(memory):
    assert rules.count_orders(memory, limit=2) == [memory.solution]
    assert memory.valid(memory.solution)


@pytest.mark.parametrize("memory", ALL, ids=IDS)
def test_a_player_can_reason_to_the_order_without_guessing(memory):
    assert rules.propagate(memory) == memory.solution


def test_forty_memories_in_five_banks_of_the_planned_sizes():
    assert memories.TOTAL == 40 and len(memories.BANKS) == 5 and all(len(b["memories"]) == 8 for b in memories.BANKS)
    for n, bank in enumerate(memories.BANKS):
        assert {len(m["scraps"]) for m in bank["memories"]} == {5 + n}
    assert memories.TOTAL_SCRAPS == 280
    assert len({m["title"] for m in memories.BY_ID.values()}) == 40
    assert len({m["day"] for m in memories.BY_ID.values()}) == 40


@pytest.mark.parametrize("memory", ALL, ids=IDS)
def test_tags_are_well_formed_and_the_scatter_is_fixed(memory):
    marks = [s["mark"] for s in memory.scraps if s["mark"]]
    assert len(marks) == len(set(marks))
    for k, scrap in enumerate(memory.scraps):
        assert scrap["text"] and len(scrap["text"]) < 130
        for key, value in scrap["tracks"].items():
            assert value in memory.tracks[key].values, (k, key, value)
        for mark in scrap["after"] + scrap["follows"]:
            assert mark in memory.marks and memory.marks[mark] != k
    again = rules.Memory(memories.BY_ID[memory.id])
    assert again.solution == memory.solution and again.corrupted == memory.corrupted
    assert sum(1 for slot, k in enumerate(memory.solution) if slot == k) <= 1, "the loose scraps must not be laid out already"


def test_corruption_grows_and_there_is_plenty_to_clean():
    assert all(not m.corrupted for m in ALL[:6])
    assert sum(len(m.corrupted) for m in ALL) >= 100
    assert max(m.corrupt for m in ALL) == 3


def test_no_scrap_or_memory_mentions_death_harm_or_makes_a_joke_of_the_mind():
    for data in memories.BY_ID.values():
        for text in [data["restored"], data["title"]] + [t for t, _tags in data["scraps"]]:
            assert not BANNED.search(text), (data["id"], text)


def test_the_provers_notice_an_ambiguous_memory_and_a_contradiction():
    loose = {"id": "x", "title": "x", "day": 1, "corrupt": 0, "tracks": {}, "restored": "x", "scraps": (("a", "@dawn"), ("b", "@noon"), ("c", "@noon"))}
    mem = rules.Memory(loose)
    assert len(rules.count_orders(mem, limit=5)) == 2 and rules.propagate(mem) is None
    broken = dict(loose, scraps=(("a", "@dawn >z"), ("b", "@noon #z[b]")))
    assert rules.count_orders(rules.Memory(broken)) == []


def test_a_track_that_changes_once_never_goes_back():
    data = {"id": "y", "title": "y", "day": 1, "corrupt": 0, "tracks": {"radio": "off|on"}, "restored": "y",
            "scraps": (("a", "radio=off @dawn"), ("b", "radio=on"), ("c", "radio=off"))}
    mem = rules.Memory(data)
    for order in rules.count_orders(mem, limit=10):
        words = [mem.scraps[k]["tracks"]["radio"] for k in order]
        assert words in (["off", "off", "on"], ["on", "off", "off"])
