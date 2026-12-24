"""R4-LGPC-5: copy and paste is one engine action, and removing several chips is another (the Desktop page's Ctrl+V and Delete)."""

import json

import game
from tests.helpers import call, fresh


def two_nots():
    """The sandbox with A -> NOT -> NOT -> X."""
    fresh()
    call("wire", dest="out:Y", src="in:A")          # solve level 1 so NOT is on the shelf
    call("start", level="sandbox")
    call("add", type="not")
    call("add", type="not")
    call("wire", dest="1.A", src="in:A")
    call("wire", dest="2.A", src="1.Y")
    return call("wire", dest="out:X", src="2.Y")


def clip_of(view):
    return {"chips": [{"id": c["id"], "type": c["type"]} for c in view["board"]["chips"]],
            "wires": {p["dest"]: p["src"] for c in view["board"]["chips"] for p in c["ins"] if p["src"]}}


def srcs(view):
    return {p["dest"]: p["src"] for c in view["board"]["chips"] for p in c["ins"]}


def test_paste_copies_the_chips_and_the_wires_between_them_as_one_undo_step():
    v = two_nots()
    before = v["stats"]
    v = call("paste", clip=clip_of(v))
    assert [c["id"] for c in v["board"]["chips"]] == [1, 2, 3, 4]
    assert srcs(v)["3.A"] == "in:A" and srcs(v)["4.A"] == "3.Y"
    assert v["board"]["lamps"][0]["src"] == "2.Y", "lamp wires are not copied"
    assert v["stats"]["chips"] == before["chips"] + 2 and v["stats"]["wires"] == before["wires"] + 2
    v = call("undo")
    assert [c["id"] for c in v["board"]["chips"]] == [1, 2]


def test_paste_keeps_a_wire_from_a_chip_still_on_the_board():
    v = two_nots()
    clip = clip_of(v)
    clip["chips"] = clip["chips"][1:]
    clip["wires"] = {"2.A": "1.Y"}
    v = call("paste", clip=clip)
    assert srcs(v)["3.A"] == "1.Y"


def test_paste_refuses_a_locked_chip_too_many_chips_and_nonsense():
    v = two_nots()
    state = json.dumps(game.get_state(), sort_keys=True)
    assert "shelf" in call("paste", clip={"chips": [{"id": 1, "type": "tiny4"}]})["note"]
    assert "will not fit" in call("paste", clip={"chips": [{"id": i, "type": "not"} for i in range(99)]})["note"]
    for junk in (None, {}, {"chips": []}, {"chips": "x"}, {"chips": [1]}, {"chips": [{"id": "1", "type": "not"}]}):
        assert call("paste", clip=junk)["note"]
    assert json.dumps(game.get_state(), sort_keys=True) == state
    v = call("paste", clip={"chips": [{"id": 9, "type": "not"}], "wires": {"9.A": "77.Y", "9.Z": "in:A", "1.A": "const:1"}})
    assert srcs(v)["3.A"] == "" and srcs(v)["1.A"] == "in:A", "bad wires are left off and no old pin is touched"


def test_remove_many_takes_the_chips_and_their_wires_in_one_step():
    two_nots()
    v = call("remove_many", ids=[1, 2, 99])
    assert v["board"]["chips"] == [] and v["board"]["wires"] == 0
    assert len(call("undo")["board"]["chips"]) == 2
    assert call("remove_many", ids=[99])["note"] and call("remove_many", ids="1")["note"]
