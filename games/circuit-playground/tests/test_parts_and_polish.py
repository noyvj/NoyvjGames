"""Milestone 4: the Parts Drawer's fourteen cards, the warnings, and the potentiometer, push button and capacitor on the page's actions."""

import json

import pytest

import drawer
import game
import parts


def do(**request):
    return json.loads(game.handle(json.dumps(request)))


@pytest.fixture(autouse=True)
def fresh():
    do(action="reset")
    do(action="layout", cols=4)


def test_every_part_has_a_card_and_filling_the_drawer_takes_all_fourteen():
    assert set(drawer.CARDS) == set(parts.ORDER) and all(30 < len(t) < 130 for t in drawer.CARDS.values())
    reply = do(action="open")
    assert not any(d["met"] or d["card"] for d in reply["wall"]["drawer"])
    for kind in parts.PLACEABLE:
        reply = do(action="place", kind=kind)
        assert any(n == "New in the Parts Drawer: %s." % parts.name(kind) for n in reply["news"])
    assert reply["totals"]["met"] == 13
    reply = do(action="wire", a="0a", b="1a")
    assert reply["totals"]["met"] == 14 and all(d["card"] for d in reply["wall"]["drawer"])
    assert do(action="remove", slot=0)["totals"]["met"] == 14


def build(text):
    game.load_state({"board": text})
    return do(action="open")


def test_warnings_say_what_and_mark_the_part_without_breaking_anything():
    reply = build("0:battery:12;1:lamp:6|0a-1a,1b-0b")
    assert any("would burn out" in w for w in reply["warnings"]) and 'class="cp-warn"' in reply["svg"]
    assert reply["cards"][1]["word"] == "too much"
    reply = build("0:battery:9;1:led:red|0a-1a,1b-0b")
    assert any("Put a resistor" in w for w in reply["warnings"])
    reply = build("0:battery:9;1:resistor:10|0a-1a,1b-0b")
    assert any("overheat" in w for w in reply["warnings"])
    reply = build("0:battery:9|0a-0b")
    assert any("carrying a lot" in w for w in reply["warnings"]) and reply["used"] == 1
    assert not build("0:battery:9;1:lamp:9|0a-1a,1b-0b")["warnings"]


def test_fixing_a_burn_out_is_noticed():
    build("0:battery:12;1:lamp:6|0a-1a,1b-0b")
    assert "too_much_pending" in game.bench.flags and "too_much_fixed" not in game.bench.flags
    do(action="value", slot=1, value="12")
    assert "too_much_fixed" in game.bench.flags


def test_the_potentiometer_dial_changes_the_lamp():
    build("0:battery:9;1:pot:1000/0;2:lamp:9|0a-1a,1w-2a,2b-0b")
    bright = do(action="open")["cards"][2]["amps"]
    dim = do(action="pot", slot=1, pos=10)["cards"][2]["amps"]
    assert bright == "30 mA" and dim == "6.9 mA"
