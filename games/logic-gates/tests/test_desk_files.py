"""R4-LGPC-9: circuits as small text files. The engine writes the board in net.py's text form and reads it onto the sandbox."""

import json

import game
import levels
import net
from tests.helpers import call, fresh, solve_all


def same(a, b):
    ids = {c["id"]: n for n, c in enumerate(a["chips"], 1)}

    def fix(ref):
        head, _, pin = ref.partition(".")
        return f"{ids[int(head)]}.{pin}" if head.isdigit() else ref

    assert [c["type"] for c in a["chips"]] == [c["type"] for c in b["chips"]]
    assert {fix(d): fix(s) for d, s in a["wires"].items()} == b["wires"]


def test_every_reference_circuit_survives_the_round_trip():
    for lv in levels.LEVELS:
        text = net.write_circuit(lv["ref"], levels.REGISTRY)
        same(lv["ref"], net.parse_circuit(text, lv["ins"], lv["outs"], levels.REGISTRY))


def test_an_unwired_pin_is_a_dash():
    circuit = {"chips": [{"id": 4, "type": "and"}], "wires": {"4.B": "in:A"}}
    text = net.write_circuit(circuit, levels.REGISTRY)
    assert text == "c1 = and(-, A)\n"
    assert net.parse_circuit(text, ["A"], [], levels.REGISTRY)["wires"] == {"1.B": "in:A"}


def test_load_circuit_fills_the_sandbox_and_can_be_undone():
    fresh()
    solve_all()
    call("start", level="sandbox")
    call("clear")
    call("add", type="not")
    v = call("load_circuit", text="# a note\np = and(A, B)\nX := p\nY := or(p, C)\n")
    assert v["level"]["id"] == "sandbox" and not v["note"].startswith("It ")
    assert [c["type"] for c in v["board"]["chips"]] == ["and", "or"]
    assert [c["type"] for c in call("undo")["board"]["chips"]] == ["not"]
    assert [c["type"] for c in call("restore")["board"]["chips"]] == ["not"]
    again = call("load_circuit", text=v["circuit_text"])
    assert again["circuit_text"] == v["circuit_text"]


def test_load_circuit_refuses_what_it_should_and_changes_nothing():
    fresh()
    before = json.dumps(game.get_state(), sort_keys=True)
    for junk in (None, 7, "", "# only a note", "hello", "X := q", "p = warp(A)\nX := p", "x" * 9000):
        assert call("load_circuit", text=junk)["note"], junk
    assert "not earned" in call("load_circuit", text="p = and(A, B)\nX := p")["note"]
    assert json.dumps(game.get_state(), sort_keys=True) == before
