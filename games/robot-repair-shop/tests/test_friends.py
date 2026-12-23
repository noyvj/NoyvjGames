"""Friends come back after the next repair, wait at the door, and every gift can always be collected. Plus the tools some gifts give."""

import json

import friends
import game
import gifts
import pytest
import robots
from test_game_handle import ask, fix_current


@pytest.fixture(autouse=True)
def fresh():
    ask(action="reset")
    yield
    ask(action="reset")


def mend(rid):
    assert ask(action="pick", robot=rid)["ok"], rid
    return fix_current()


def test_a_repaired_friend_visits_after_the_next_repair_and_waits():
    v = mend("pip")
    assert v["door"] == [] and v["totals"]["friends"] == 1 and v["friends"][0]["state"] == "later"
    v = mend("button")
    assert [d["id"] for d in v["door"]] == ["pip"] and "Someone is at the door." in v["message"]
    v = mend("moth")
    assert [d["id"] for d in v["door"]] == ["pip", "button"], "nobody ever leaves the door"
    v = ask(action="visit", robot="pip")
    assert v["totals"]["gifts"] == 1 and "Teacup with a chip" in v["message"] and v["friends"][0]["gift"]["name"] == "Teacup with a chip"
    assert not ask(action="visit", robot="pip")["ok"] and not ask(action="visit", robot="wick")["ok"] and not ask(action="visit")["ok"]


def test_a_tune_up_also_brings_visitors():
    mend("pip")
    assert ask(action="test")["door"] == [], "the robot just tuned does not knock on its own repair"
    mend("button")
    mend("moth")
    ask(action="pick", robot="pip")
    v = ask(action="test")
    assert "moth" in [d["id"] for d in v["door"]]


def test_when_every_robot_is_fixed_nobody_is_left_waiting():
    shop = game.shop
    for rid in robots.ORDER:
        shop.fixed.add(rid)
        friends.on_repair(shop, rid)
    assert shop.queue == [] and shop.door == list(robots.ORDER)
    for rid in list(shop.door):
        assert friends.collect(shop, rid)
    assert shop.gifts == set(robots.ORDER)


def test_a_save_can_never_lose_a_gift():
    game.load_state({"fixed": ["pip", "button", "moth"], "gifts": ["button", "wick"], "door": ["moth", "tansy"], "queue": ["moth", "x", "moth"]})
    assert game.shop.queue == ["pip"] and game.shop.door == ["moth"] and game.shop.gifts == {"button"}
    data = json.loads(json.dumps(game.get_state()))
    game.load_state(data)
    assert game.get_state() == data


def test_every_robot_has_one_gift_and_each_tool_comes_from_one_robot():
    assert set(robots.ORDER) <= set(gifts.GIFTS)
    for g in gifts.GIFTS.values():
        assert g["kind"] in gifts.KINDS and g["name"] and g["text"].endswith((".", "'")) and (g["tool"] != "") == (g["kind"] == "tool")
    assert sorted(g["tool"] for g in gifts.GIFTS.values() if g["tool"]) == sorted(gifts.TOOLS)
    names = [g["name"] for g in gifts.GIFTS.values()]
    assert len(set(names)) == len(names)


def give(tool):
    rid = gifts.tool_robot(tool)
    game.shop.fixed.add(rid)
    game.shop.gifts.add(rid)


def test_chalk_notes_appear_with_the_gift_and_say_what_is_known():
    assert ask(action="press", cmd=0)["robot"]["notes"] == []
    give("chalk")
    notes = ask(action="open")["robot"]["notes"]
    assert notes[0]["lines"][0] == "Port 1 drives turns right." and notes[0]["lines"][1].startswith("Port 2 drives one of:")


def test_the_twin_probe_needs_the_gift_and_counts_as_one_probe():
    assert not ask(action="press", cmd=0, also=1)["ok"]
    give("twin")
    v = ask(action="press", cmd=0, also=1)
    assert v["ok"] and v["robot"]["probes"] == 1 and v["message"].startswith("Hello and Tea time together:")
    assert "at once, so which port" in v["robot"]["log"][-1]
    assert not ask(action="press", cmd=0, also=0)["ok"] and not ask(action="press", cmd=0, also=9)["ok"]
    data = json.loads(json.dumps(game.get_state()))
    game.load_state(data)
    assert ask(action="open")["robot"]["log"] == v["robot"]["log"]


def test_shelves_open_at_four_of_six():
    v = ask(action="open")
    assert [s["open"] for s in v["shelves"]][:2] == [True, False] and "Opens when 4" in v["shelves"][1]["need"]
    assert not ask(action="pick", robot=robots.SHELVES[1]["robots"][0].id)["ok"]
    for rid in [r.id for r in robots.SHELVES[0]["robots"]][:4]:
        v = mend(rid)
    assert v["shelves"][1]["open"] and ask(action="pick", robot=robots.SHELVES[1]["robots"][0].id)["ok"]


def test_every_robot_can_be_fixed_through_the_real_actions_in_shop_order():
    for rid in robots.ORDER:
        v = mend(rid)
        assert v["verdict"]["kind"] == "fixed" and v["verdict"]["tag"], rid
    for rid in list(game.shop.door):
        ask(action="visit", robot=rid)
    assert ask(action="open")["totals"]["gifts"] == len(robots.ALL_ROBOTS) - len(game.shop.queue)


def test_there_are_thirty_six_robots_on_six_shelves_and_thirty_six_gifts():
    assert len(robots.ALL_ROBOTS) == 36 == len(gifts.GIFTS) == len(set(robots.ORDER))
    assert [len(s["robots"]) for s in robots.SHELVES] == [6] * 6
    assert len({r.name for r in robots.ALL_ROBOTS}) == 36 and len({r.story for r in robots.ALL_ROBOTS}) == 36
    assert [r.n for r in robots.SHELVES[0]["robots"]] == [3] * 6 and [r.n for r in robots.SHELVES[5]["robots"]] == [6] * 6
    assert all(r.chain for r in robots.SHELVES[4]["robots"]) and all({"mirror", "stuck", "twice"} == set(r.bays[0].faults) for r in robots.SHELVES[5]["robots"])
