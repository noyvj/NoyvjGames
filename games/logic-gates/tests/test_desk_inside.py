"""R4-LGPC-4: the engine draws the circuit inside a built chip; nothing about the board or the save changes."""

import json

import game
import levels
from tests.helpers import call, fresh, solve_all


def built_chip_board():
    """Everything solved, the sandbox with one XOR (a built chip) fed by A and B."""
    fresh()
    solve_all()
    call("start", level="sandbox")
    call("clear")
    assert levels.REGISTRY["xor"]["kind"] == "xor"
    call("add", type="half_add")
    call("wire", dest="1.A", src="in:A")
    return call("wire", dest="1.B", src="in:B")


def test_inside_a_chip_on_the_board_uses_its_inputs_and_changes_nothing():
    built_chip_board()
    call("flip", name="A")
    state = json.dumps(game.get_state(), sort_keys=True)
    v = call("inside", id=1)
    seen = v["inside"]
    assert seen["label"] == "HALF ADDER" and seen["id"] == 1
    assert seen["inputs"] == [{"pin": "A", "value": 1}, {"pin": "B", "value": 0}]
    assert "<svg" in seen["svg"] and seen["text"]
    assert json.dumps(game.get_state(), sort_keys=True) == state and not v["note"]
    assert call("inside")["inside"] is None


def test_inside_from_the_shelf_and_the_refusals():
    built_chip_board()
    assert call("inside", type="half_add")["inside"]["inputs"] == [{"pin": "A", "value": 0}, {"pin": "B", "value": 0}]
    call("inside")
    for junk in ({"type": "and"}, {"type": "nope"}, {"id": 77}):
        v = call("inside", **junk)
        assert v["inside"] is None and "built" in v["note"]
    fresh()
    assert call("inside", type="half_add")["inside"] is None, "not before it is earned"


def test_every_built_chip_can_be_drawn():
    built_chip_board()
    for chip, d in levels.REGISTRY.items():
        if d["kind"] == "net":
            assert call("inside", type=chip)["inside"]["svg"].startswith("<svg"), chip
    call("inside")


def test_the_window_closes_itself_when_its_chip_goes_or_the_level_changes():
    built_chip_board()
    call("inside", id=1)
    assert call("remove", id=1)["inside"] is None
    call("undo")
    assert call("start", level="sandbox")["inside"] is None
