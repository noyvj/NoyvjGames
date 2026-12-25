"""R4-PC-5: every patch of the valley can be restored, and finishing one paints it."""
import json


def _play(m, patch):
    assert m.valley_open(patch)
    for _season in range(80):
        state = json.loads(m.valley_json())
        if state["restored"]:
            return state["season"]
        for i in range(len(state["cells"])):
            m.valley_act(i)
        m.valley_season()
    return None


def test_every_patch_can_be_restored(game_env):
    m = game_env.module
    assert len(m.VALLEY_PATCHES) == 12
    for patch in range(12):
        assert _play(m, patch) is not None, patch
    assert sorted(m.valley_done()) == list(range(12))


def test_actions_are_limited_and_a_new_visit_picks_the_next_patch(game_env):
    m = game_env.module
    state = json.loads(m.valley_json())
    assert state["patch"] == 0 and state["actions"] == 3
    open_cells = [i for i, c in enumerate(state["cells"]) if c != "rock"]
    for i in open_cells[:3]:
        assert m.valley_act(i) is True
    assert m.valley_act(open_cells[3]) is False and m.valley_act(99) is False
    m.grove_set("valley_run", {"patch": 0, "cells": ["x"]})
    m.grove_set("valley_done", [0])
    assert json.loads(m.valley_json())["patch"] == 1
