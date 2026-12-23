"""Audit tests for the puzzle shelf engine (R4-CLP-23 step 1): dispatch, the no-puzzle case, the stored round, order and reset."""
import json

import pytest

import game
from core import S, reset_engine


@pytest.fixture(autouse=True)
def fresh_engine():
    reset_engine()
    yield
    reset_engine()


def call(action, **kwargs):
    return json.loads(game.handle({"action": action, **kwargs}))


def test_both_actions_are_registered_as_mutators():
    assert game._MUTATORS["bookmark"].__name__ == "_act_bookmark"
    assert game._MUTATORS["unbookmark"].__name__ == "_act_unbookmark"


def test_a_fresh_engine_has_an_empty_shelf():
    assert S["bookmarks"] == []


def test_bookmarking_with_no_puzzle_open_is_refused():
    assert S["session"] is None
    res = call("bookmark", name="Nice")
    assert res["ok"] is False
    assert "puzzle" in res["error"].lower()
    assert S["bookmarks"] == []


def test_the_round_of_the_open_puzzle_is_stored():
    call("boot")  # the page always boots first; without it "start" has no current set and fails
    call("start", section="s1", round=2)
    assert call("bookmark", name="Third")["ok"] is True
    assert S["bookmarks"][0]["round"] == 2


def test_replacing_a_name_keeps_its_place_and_takes_the_new_puzzle():
    call("boot")
    call("start", section="s1", round=0)
    call("bookmark", name="A")
    call("bookmark", name="B")
    assert call("start", section="s1", round=1)["ok"] is True
    call("bookmark", name="A")
    assert [b["name"] for b in S["bookmarks"]] == ["A", "B"]
    assert S["bookmarks"][0]["round"] == 1


def test_a_name_is_trimmed_and_thirty_characters_fit():
    call("boot")
    call("start", section="s1")
    assert call("bookmark", name="  " + "x" * 30 + "  ")["ok"] is True
    assert S["bookmarks"][0]["name"] == "x" * 30


def test_a_full_shelf_still_allows_replacing_an_existing_name():
    call("boot")
    call("start", section="s1")
    for i in range(20):
        call("bookmark", name=f"b{i}")
    assert call("bookmark", name="b3")["ok"] is True
    assert len(S["bookmarks"]) == 20


def test_unbookmark_needs_the_exact_name_and_reset_empties_the_shelf():
    call("boot")
    call("start", section="s1")
    call("bookmark", name="Nice")
    assert call("unbookmark", name="nice")["ok"] is False
    assert len(S["bookmarks"]) == 1
    assert call("reset")["ok"] is True
    assert S["bookmarks"] == []
