"""QA-2: a hand-edited save with a value of the wrong shape must load (with the field replaced), never raise."""
import json

import pytest


def _base(game):
    return json.loads(json.dumps(game.get_state()))


def test_a_log_entry_with_an_endless_round_number_is_dropped(game_env):
    game = game_env.module
    state = _base(game)
    state["science_log"] = [{"region": "A", "round": float("inf"), "text": "x"},
                            {"region": "A", "round": float("nan"), "text": "y"},
                            {"region": "A", "round": 2, "text": "kept"}]
    assert game.load_state(state)
    assert [e["text"] for e in game.get_state()["science_log"]] == ["kept"]


@pytest.mark.parametrize("bad", [[], ["A"], {}, {"a": 1}])
def test_a_list_or_dict_where_a_name_belongs_is_refused_not_raised(game_env, bad):
    game = game_env.module
    state = _base(game)
    state["crises"] = {"on": True, "active": [{"kind": "x", "region": bad, "left": 1, "base": 1, "need": 1}]}
    state["stabilise"] = {"on": True, "open": [{"region": bad, "round": 1, "cells": []}]}
    state["survey"] = {"on": True, "seed": 0, "revealed": [bad]}
    state["challenge"] = {"id": next(iter(game.CHALLENGE_BY_KEY)), "done": {"saved": 1.0, "medal": bad}}
    assert game.load_state(state)
    saved = game.get_state()
    assert not {"crises", "stabilise", "survey", "challenge"} & set(saved)
    text = game_env.elements["load-notice-text"].innerText
    for name in ("crisis events", "challenge ladder run"):
        assert name in text
    game_env.advance_round()
    assert game.region.round_number == 2


def test_a_region_name_from_a_save_is_shown_as_text_not_markup(game_env):
    game = game_env.module
    state = _base(game)
    state["science_log"] = [{"region": "<b>", "round": 2, "text": "x"}]
    assert game.load_state(state)
    html = game.science_log_html()
    assert "<b>" not in html and "&lt;b&gt;" in html
