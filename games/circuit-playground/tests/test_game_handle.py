"""The engine through its one entry point: placing, wiring, switching, stepping, undoing and refusing."""

import json

import pytest

import game
import parts


def do(**request):
    return json.loads(game.handle(json.dumps(request)))


@pytest.fixture(autouse=True)
def fresh():
    do(action="reset")
    do(action="layout", cols=4)


def place(kind, **extra):
    reply = do(action="place", kind=kind, **extra)
    assert reply["ok"], reply["message"]
    return reply["placed"]


def card(reply, slot):
    return next(c for c in reply["cards"] if c["slot"] == slot)


def lamp_circuit():
    b, s, lamp = place("battery"), place("switch"), place("lamp")
    for a, c in (("%da" % b, "%da" % s), ("%db" % s, "%da" % lamp), ("%db" % lamp, "%db" % b)):
        reply = do(action="wire", a=a, b=c)
    return b, s, lamp, reply


def test_a_battery_a_switch_and_a_lamp():
    _b, s, lamp, reply = lamp_circuit()
    assert card(reply, lamp)["word"] == "dark"
    reply = do(action="toggle", slot=s)
    assert card(reply, lamp)["word"] == "bright" and card(reply, lamp)["volts"] == "9.00 V" and card(reply, lamp)["amps"] == "30 mA"
    assert reply["totals"]["built"] == 1 and reply["totals"]["met"] == 4            # three parts and the wire


def test_wiring_the_same_two_ends_again_parts_them_and_undo_restores():
    _b, s, _lamp, reply = lamp_circuit()
    assert reply["wires"] == 3
    reply = do(action="wire", a="%da" % s, b="0a")
    assert reply["wires"] == 2
    reply = do(action="undo")
    assert reply["wires"] == 3


def test_clear_keeps_what_was_found_and_can_be_undone():
    lamp_circuit()
    reply = do(action="clear")
    assert reply["used"] == 0 and reply["totals"]["met"] == 4
    assert do(action="undo")["used"] == 3


def test_values_flip_move_and_remove():
    r = place("resistor")
    assert card(do(action="value", slot=r, value="4700"), r)["value"] == "4700"
    assert not do(action="value", slot=r, value="4701")["ok"]
    assert do(action="flip", slot=r)["ok"]
    reply = do(action="move", slot=r, to=11)
    assert reply["placed"] == 11 and reply["cards"][0]["slot"] == 11
    assert do(action="remove", slot=11)["used"] == 0


def test_the_push_button_and_the_dial():
    b, lamp = place("battery"), place("lamp")
    button, pot = place("button"), place("pot")
    do(action="wire", a="%da" % b, b="%da" % button)
    do(action="wire", a="%db" % button, b="%da" % lamp)
    do(action="wire", a="%db" % lamp, b="%db" % b)
    assert card(do(action="hold", slot=button, down=True), lamp)["word"] == "bright"
    assert card(do(action="hold", slot=button, down=False), lamp)["word"] == "dark"
    assert card(do(action="pot", slot=pot, pos=8), pot)["pos"] == 8
    assert not do(action="pot", slot=pot, pos=11)["ok"]


def test_step_charges_and_undo_takes_it_back():
    assert not do(action="step")["ok"]
    b, r, c = place("battery"), place("resistor"), place("capacitor")
    do(action="value", slot=r, value="1000")
    for a, z in (("%da" % b, "%da" % r), ("%db" % r, "%da" % c), ("%db" % c, "%db" % b)):
        do(action="wire", a=a, b=z)
    reply = do(action="step")
    assert card(reply, c)["charge"] == "3.00 V"
    assert card(do(action="undo"), c)["charge"] == "0.00 V"
    for _ in range(8):
        do(action="step")
    assert "charged" in game.bench.flags
    assert card(do(action="discharge", slot=c), c)["charge"] == "0.00 V"


def test_the_board_holds_24_parts():
    for _ in range(parts.SLOTS):
        place("ground")
    assert not do(action="place", kind="lamp")["ok"]


@pytest.mark.parametrize("request_", [
    {"action": "place", "kind": "wire"}, {"action": "place", "kind": "lamp", "slot": 99}, {"action": "place", "kind": "lamp", "slot": "1"},
    {"action": "remove", "slot": 3}, {"action": "move", "slot": 0, "to": -1}, {"action": "toggle", "slot": None},
    {"action": "wire", "a": "0a", "b": "0a"}, {"action": "wire", "a": {"x": 1}, "b": 4}, {"action": "unwire", "a": "0a", "b": "1a"},
    {"action": "undo"}, {"action": "clear"}, {"action": "layout", "cols": 5},
])
def test_refusals_are_normal_views(request_):
    reply = do(**request_)
    assert reply["ok"] is False and reply["message"] and "svg" in reply


def test_unknown_and_broken_requests():
    assert "error" in json.loads(game.handle("{"))
    assert "error" in do(action="fly")
    assert "error" in do(action=["x"])
