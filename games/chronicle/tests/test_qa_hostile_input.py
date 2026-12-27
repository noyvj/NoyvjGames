"""QA-2 regressions: hand-edited saves and odd requests must never raise, and nothing a save holds is thrown away."""
import copy
import json

import pytest

import game

SET = "presidents-sample"
BAD = [[], {}, [1], [[]], {"a": 1}]


def _put(path, value):
    state = json.loads(json.dumps(value))
    for key in reversed(path):
        state = [state] if key == 0 else {key: state}
    return state


@pytest.mark.parametrize("path", [
    ("session", "set"), ("web_session", "set"), ("myth_session", "set"), ("account_session", "set"),
    ("decision_session", "set"), ("classrun", "set"), ("settings", "set"), ("settings", "mode"),
    ("bookmarks", 0, "name"), ("bookmarks", 0, "mode"), ("restores", 0, "mode"), ("restores", 0, "data"),
    ("pins", 0, "set"), ("achievements_earned",), ("sets", SET, "decided", "d-sumter", "picked"),
    ("sets", SET, "web_solved"), ("sets", SET, "srs"), ("account_session", "locked"),
])
@pytest.mark.parametrize("junk", BAD)
def test_a_save_holding_the_wrong_kind_of_value_still_loads(g, path, junk):
    g.load_state(_put(path, junk))
    assert g.handle_dict({"action": "boot"})["ok"]
    json.dumps(g.get_state(), allow_nan=False)


def test_an_unhashable_decision_pick_is_dropped(g):
    did = g.SETS[SET].decisions[0]["id"]
    g.load_state({"sets": {SET: {"decided": {did: {"picked": ["x"]}}}}})
    assert g.get_state()["sets"][SET]["decided"] == {}


@pytest.mark.parametrize("request_", [
    {"action": []}, {"action": {}}, {"action": "lanes", "set": ["x"]}, {"action": "card", "event": []},
    {"action": "tree_unlock", "node": {}}, {"action": "lens", "node": []},
    {"action": "class_answer", "choice": []},
])
def test_an_unhashable_request_value_is_refused_in_words(g, request_):
    g.handle_dict({"action": "class_start"})
    res = json.loads(g.handle(json.dumps(request_)))
    assert not res["ok"] and res["error"] and "Engine error" not in res["error"]


LATER_SET = {
    "learned": ["e1"], "solved": {"s:0": {"checks": 2}}, "revealed": ["s:1"], "threads": ["r1"], "sorted": ["c1"],
    "judged": ["a/p"], "decided": {"d": {"picked": "o"}},
    "web_solved": {"w:0": {"misses": 0}}, "myth_solved": {"m:0": {"checks": 1}}, "account_solved": {"a:0": {"checks": 3}},
    "srs": {"ev:e1": {"step": 1, "due": 3, "last": 1, "asked": 2, "right": 1}},
}


def test_every_part_of_a_missing_sets_progress_is_written_back(g):
    g.load_state({"sets": {"later-set": copy.deepcopy(LATER_SET)}})
    assert g.get_state()["sets"]["later-set"] == LATER_SET


def test_loading_twice_joins_a_missing_sets_progress(g):
    g.load_state({"sets": {"later-set": copy.deepcopy(LATER_SET)}})
    g.load_state({"sets": {"later-set": {"learned": ["e2"], "solved": {"s:0": {"checks": 5}},
                                         "srs": {"ev:e2": {"step": 9999}}}}})
    held = g.get_state()["sets"]["later-set"]
    assert held["learned"] == ["e1", "e2"] and held["solved"] == {"s:0": {"checks": 2}}
    assert held["web_solved"] == LATER_SET["web_solved"] and held["srs"] == LATER_SET["srs"]


def test_the_writers_lens_names_dates_readably(g):
    import tree
    cset = game.SETS[SET]
    g._prog(SET)["learned"] |= set(cset.events)
    g._prog(SET)["judged"] |= set(cset.passage_keys())
    text = json.dumps(tree._lens_writers(cset))
    assert "Written: None" not in text and "1863-11-19" not in text
    assert "undated web page" in text and "19 November 1863" in text


def test_the_pages_report_reasons_match_the_engines():
    import re
    from pathlib import Path

    import report
    page = (Path(report.__file__).parent / "app-4-panels.js").read_text(encoding="utf-8")
    block = page.split("var reasons = [", 1)[1].split("];", 1)[0]
    assert tuple(re.findall(r'\["(\w+)", "([^"]+)"\]', block)) == report.REASONS
