"""R4-PX-24: unpack the crate by reading the labels."""
import json

import game
import room_crate as c


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def setup_function():
    call(action="reset")


def test_every_label_can_be_read_and_fits_the_spots():
    assert len(c.CRATES) == 8
    for labels in c.CRATES:
        assert 3 <= len(labels) <= len(c.SPOTS)
        for label in labels:
            thing, count = c.wanted(label)
            assert (thing in c.THINGS and 1 <= count <= 7) or (label.endswith(" n") and count == 0)


def test_labels_are_read_to_fill_a_crate():
    game.state.contact["compound"] = True
    room = call(action="room", room="crate")["room"]
    assert [x["id"] for x in room["crates"]] == ["crate1", "crate2", "crate3", "crate4"]
    assert "holds" not in room["crates"][0]["spots"][0]
    right = [list(c.wanted(label)) for label in c.CRATES[0]]
    part = call(action="room", room="crate", op="place", crate="crate1", placed=right[:2] + [["", 1]])
    assert part["result"] == {"crate": "crate1", "right": 2, "total": 3}
    done = call(action="room", room="crate", op="place", crate="crate1", placed=right)
    assert done["room"]["crates"][0]["spots"][0]["holds"] == "1 small water"
    assert call(action="room", room="crate", op="place", crate="crate5", placed=[])["result"] is None


def test_later_crates_count():
    game.state.contact.update(compound=True, bridge=True)
    right = [list(c.wanted(label)) for label in c.CRATES[4]]
    wrong = [list(x) for x in right]
    wrong[0][1] += 1
    assert call(action="room", room="crate", op="place", crate="crate5", placed=wrong)["result"]["right"] == 2
    assert call(action="room", room="crate", op="place", crate="crate5", placed=right)["result"]["right"] == 3
