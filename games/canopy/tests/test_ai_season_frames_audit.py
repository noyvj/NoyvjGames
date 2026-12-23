"""Audit tests for the season time-lapse frames (R4-CAPC-6 steps 1-2): the saved shape and the load validation."""
import copy
import json


def _frame(**over):
    frame = {"n": 1, "label": "Spring", "cols": 3, "cells": "PPPBBB"}
    frame.update(over)
    return frame


def test_a_cell_string_with_a_space_or_other_letter_is_rejected(game_env):
    m = game_env.module
    for cells in ("PP PBB", "PPPBBb", "PPPBBQ"):
        game_env.reset_session()
        m.load_state({"season_frames": [_frame(cells=cells)]})
        assert m.season_frames == [], cells


def test_every_cell_letter_is_accepted(game_env):
    m = game_env.module
    game_env.reset_session()
    m.load_state({"season_frames": [_frame(cells="PBRCXP")]})
    assert [f["cells"] for f in m.season_frames] == ["PBRCXP"]


def test_bad_cols_and_counts_are_rejected(game_env):
    m = game_env.module
    bad = [_frame(cols=True), _frame(cols=0), _frame(cols=41), _frame(cols=4), _frame(n=0),
           _frame(n="x"), _frame(cells=""), _frame(cells="P" * 1601, cols=1)]
    game_env.reset_session()
    m.load_state({"season_frames": bad + ["x", None, 5]})
    assert m.season_frames == []


def test_label_is_cut_and_a_non_string_label_becomes_empty(game_env):
    m = game_env.module
    game_env.reset_session()
    m.load_state({"season_frames": [_frame(label="L" * 50), _frame(n=2, label=7)]})
    assert m.season_frames[0]["label"] == "L" * 20
    assert m.season_frames[1]["label"] == ""


def test_only_the_newest_twenty_are_kept_on_load(game_env):
    m = game_env.module
    game_env.reset_session()
    m.load_state({"season_frames": [_frame(n=i) for i in range(1, 31)]})
    assert [f["n"] for f in m.season_frames] == list(range(11, 31))


def test_loading_a_save_without_the_key_clears_frames_that_were_present(game_env):
    m = game_env.module
    game_env.tick(40)
    assert m.season_frames
    m.load_state({})
    assert m.season_frames == []


def test_the_saved_frames_survive_a_json_round_trip_and_do_not_alias_the_live_list(game_env):
    m = game_env.module
    game_env.tick(80)
    data = json.loads(json.dumps(m.get_state()))
    assert len(data["season_frames"]) == 2
    saved = m.get_state()["season_frames"]
    saved[0]["cells"] = "XXXX"
    assert m.season_frames[0]["cells"] != "XXXX"
    game_env.reset_session()
    m.load_state(copy.deepcopy(data))
    assert m.season_frames == data["season_frames"]
    assert m.season_frames[0] is not data["season_frames"][0]
