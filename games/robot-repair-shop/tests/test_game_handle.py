"""The engine's actions, the way the page sends them."""

import json

import game
import pytest
import robots


def ask(**request):
    return json.loads(game.handle(json.dumps(request)))


@pytest.fixture(autouse=True)
def fresh():
    ask(action="reset")
    yield
    ask(action="reset")


def fix_current():
    robot = game.shop.robot
    cables, parts = robot.fix()
    for k, bay_parts in enumerate(parts):
        for port, part in bay_parts.items():
            ask(action="part", bay=k, port=port, part=part)
    for k, want in enumerate(cables):
        for socket, port in enumerate(want):
            if game.shop.attempt.cables[k][socket] != port:
                assert ask(action="plug", bay=k, socket=socket, port=port)["ok"]
    return ask(action="test")


def totals(fixed=0, gifts=0, tags=0, clean=0):
    return {"robots": len(robots.ALL_ROBOTS), "fixed": fixed, "friends": fixed, "gifts": gifts, "tags": tags, "clean": clean}


def test_a_fresh_view_has_the_first_robot_on_the_bench():
    v = ask(action="open")
    r = v["robot"]
    assert v["ok"] and r["id"] == robots.ORDER[0] and r["name"] == "Pip" and r["words"] == ["Hello", "Tea time", "Good night"]
    assert len(r["bays"]) == 1 and "rr-bay" in r["bays"][0]["svg"] and "rr-robot" in r["figures"][0]["svg"]
    assert r["mood"] == "waiting" and r["log"] == [] and not r["fixed"] and r["probes"] == 0
    assert v["totals"] == totals()


def test_a_probe_says_what_moved_and_is_written_in_the_log():
    v = ask(action="press", cmd=0)
    assert v["message"] == "Hello: Pip turns right." and v["robot"]["mood"] == "puzzled"
    assert v["robot"]["log"] == ["Hello (port 1): turns right."] and v["robot"]["probes"] == 1
    assert "Turns right." in v["robot"]["figures"][0]["caption"]


def test_moving_a_cable_swaps_the_two_cables():
    v = ask(action="plug", bay=0, socket=0, port=2)
    assert v["robot"]["bays"][0]["cables"] == [2, 1, 0] and v["robot"]["rewires"] == 1
    assert "Hello now runs to port 3, and Good night moves to port 1." == v["message"]
    again = ask(action="plug", bay=0, socket=0, port=2)
    assert not again["ok"] and game.shop.attempt.rewires == 1


def test_a_wrong_test_run_says_right_or_wrong_and_costs_only_the_tag():
    v = ask(action="test")
    assert [row["right"] for row in v["test"]] == [False, False, False] and v["verdict"]["kind"] == "wrong" and v["robot"]["fails"] == 1
    v = fix_current()
    assert v["verdict"]["kind"] == "fixed" and not v["verdict"]["tag"] and not v["verdict"]["first_run"]
    assert v["robot"]["fixed"] and not v["robot"]["tag"] and v["totals"]["fixed"] == 1


def test_fixing_first_go_with_few_probes_earns_the_tag():
    v = fix_current()
    assert v["verdict"] == {"kind": "fixed", "first_run": True, "tag": True, "caption": robots.ALL_ROBOTS[0].caption, "right": 3, "of": 3}
    assert v["robot"]["tag"] and v["totals"] == totals(1, 0, 1, 1)
    assert all(row["right"] for row in v["test"]) and v["message"].startswith("Pip is fixed!")


def test_too_many_probes_keeps_the_fix_but_not_the_tag():
    for _ in range(3):
        ask(action="press", cmd=0)
    v = fix_current()
    assert v["verdict"]["kind"] == "fixed" and not v["verdict"]["tag"]


def test_testing_a_fixed_robot_again_is_a_tune_up_and_take_apart_keeps_the_fix():
    fix_current()
    assert ask(action="test")["verdict"]["kind"] == "tune"
    v = ask(action="restart")
    assert v["robot"]["fixed"] and v["robot"]["bays"][0]["cables"] == [0, 1, 2] and v["robot"]["log"] == [] and v["robot"]["probes"] == 0
    assert not ask(action="restart")["ok"]
    assert v["tally"]["restarts"] == 1


def test_next_goes_to_the_next_robot_not_fixed():
    fix_current()
    v = ask(action="next")
    assert v["robot"]["id"] == robots.ORDER[1]


def test_pick_moves_the_bench_and_refuses_unknown_robots():
    assert ask(action="pick", robot=robots.ORDER[2])["robot"]["id"] == robots.ORDER[2]
    for bad in (None, "nope", 4):
        assert not ask(action="pick", robot=bad)["ok"]


@pytest.mark.parametrize("request_", [
    {"action": "press", "cmd": 3}, {"action": "press", "cmd": -1}, {"action": "press", "cmd": True}, {"action": "press"},
    {"action": "plug", "bay": 1, "socket": 0, "port": 0}, {"action": "plug", "bay": 0, "socket": 0, "port": 9},
    {"action": "part", "bay": 0, "port": 0, "part": "inverter"}, {"action": "part", "bay": 0, "port": 0, "part": "laser"},
    {"action": "part", "bay": 0, "port": 0, "part": ""}, {"action": "restart"}])
def test_bad_requests_change_nothing(request_):
    v = ask(**request_)
    assert not v["ok"] and v["message"] and game.get_state() == {}


def test_unknown_actions_and_rubbish_are_reported():
    assert "error" in ask(action="nope") and "error" in json.loads(game.handle("{")) and "error" in json.loads(game.handle("[1]"))
    assert "error" in ask(action=["open"])
