"""The walker, the ledger and the reachability checker, on a two-scene story."""

import pytest

from graph import choose, holds, make_story, open_choices, pick, said, scene, start, walk
from ledger import ledger
from reach import explore, route_to, unused

T = make_story("a", [
    scene("a", 1, [["Ilse", "Hello."]], [pick("Pay", "b", {"fairness": 1}, "paid"), pick("Wait", "b", {"reservoir": -2}, harms="dev")], facts={"x": 1}),
    scene("b", 2, [["Hamid", "Well?"]], [pick("Share", "end-share", needs=["min", "fairness", 1]), pick("Keep", "end-keep"),
                                         pick("Own up", "end-own", needs=["flag", "nope"])], facts={"x": 1}),
], {"end-share": {"title": "Shared", "text": ["."]}, "end-keep": {"title": "Kept", "text": ["."]}, "end-own": {"title": "Owned", "text": ["."]}})


def test_a_choice_changes_a_copy_of_the_state():
    s = start(T)
    assert s["stats"] == {"reservoir": 31, "trust": 0, "fairness": 0}
    s1 = choose(T, s, 0)
    assert s1["stats"]["fairness"] == 1 and s1["flags"] == ["paid"] and s1["seen"] == ["a", "b"] and s["seen"] == ["a"]
    assert open_choices(T, s1) == [0, 1] and open_choices(T, choose(T, s, 1)) == [1]
    with pytest.raises(ValueError):
        choose(T, choose(T, s, 1), 0)
    end = walk(T, [0, 0])
    assert end["ending"] == "end-share" and open_choices(T, end) == []
    assert holds(None, s) and holds(["max", "trust", 0], s) and not holds(["min", "fairness", 1], s)


def test_two_scenes_cannot_share_an_id():
    with pytest.raises(ValueError):
        make_story("a", [T["scenes"]["a"]] * 2, {})


def test_conditional_lines():
    assert said(["a", "b"], set())
    assert said(["a", "b", "x:y"], {"x:y"}) and not said(["a", "b", "x:y"], set())
    assert said(["a", "b", "!x:y"], set()) and not said(["a", "b", "!x:y"], {"x:y"})


def test_the_ledger_lists_clashes():
    assert ledger(T["scenes"].values()) == ({"x": 1}, [])
    assert ledger([{"id": "p", "facts": {"x": 1}}, {"id": "q", "facts": {"x": 2, "y": 3}}]) == ({"x": 1, "y": 3}, [["x", "q"]])


def test_reachability():
    r = explore(T)
    assert r["scenes"] == ["a", "b"] and r["endings"] == ["end-keep", "end-share"] and r["dead"] == []
    assert r["routes"] == {"end-share": [0, 0], "end-keep": [0, 1]}
    assert route_to(T, "end-keep", [1]) == [1, 1] and route_to(T, "end-share", [1]) == [0, 0] and route_to(T, "end-own") is None
    assert unused(T, r) == [["b", 2]]
