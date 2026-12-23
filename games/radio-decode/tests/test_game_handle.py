"""The engine through `handle`: tuning, the bench, filing, and that nothing is ever lost by being wrong."""

import json

import bench as benches
import dial
import game
import messages
from helpers import fresh, h, solve


def test_a_fresh_game_saves_as_nothing_and_shows_an_empty_bench():
    v = fresh()
    assert v["bench"] is None and v["totals"]["decoded"] == 0 and v["receiver"]["pos"] == game.START_POS
    assert game.get_state() == {}


def test_the_knob_locks_within_one_step_and_counts_a_turn_only_when_let_go():
    fresh()
    spot = messages.ALL[0]["position"]
    v = h("tune", pos=spot + 6, live=True)
    assert v["bench"] is None and v["tally"]["turns"] == 0 and not v["receiver"]["locked"] and v["receiver"]["preview"]
    v = h("tune", pos=spot + 3, live=True)
    v = h("tune", pos=spot + 1)
    assert v["receiver"]["locked"] and v["bench"]["id"] == messages.ALL[0]["id"] and v["tally"]["turns"] == 1
    assert h("tune", pos=spot + 1)["tally"]["turns"] == 1                 # no movement, no turn
    v = h("turn", by=40)
    assert v["tally"]["turns"] == 2 and v["bench"]["id"] == messages.ALL[0]["id"], "the captured signal stays on the bench"
    assert h("turn", by=-500)["ok"] is False and h("tune", pos=dial.POS_MAX + 1)["ok"] is False
    assert h("turn", by=-200)["receiver"]["pos"] == 0


def test_next_goes_to_stations_not_yet_decoded_and_skips_filed_ones():
    fresh()
    assert h("next")["bench"]["id"] == "n01"
    assert h("next")["bench"]["id"] == "n02"
    solve("n03")
    h("jump", id="n02")
    assert h("next")["bench"]["id"] == "n04"


def test_a_message_of_bits_is_read_with_matching_fill_and_filed():
    fresh()
    h("jump", id="n01")
    assert h("file")["ok"] is False                                        # no decoder yet: not an attempt
    v = h("decoder", slot=1, name="bits")
    assert v["bench"]["reading"] and len(v["bench"]["table"]) == 26 and "·" in v["bench"]["output"]
    assert h("file")["message"].startswith("Some symbols are not read yet") and game.game.tally["attempts"] == 0
    text = messages.reading_text(messages.BY_ID["n01"])
    first = benches.readable_index(messages.BY_ID["n01"])[0]
    v = h("read", i=first, letter=text[first].lower(), all=True)
    assert "places" in v["message"], "I appears twice in this message"
    v = solve("n01")
    assert v["verdict"]["kind"] == "filed" and v["totals"]["decoded"] == 1 and v["bench"]["filed"]
    assert v["bench"]["log"] == messages.BY_ID["n01"]["plain"] and v["bench"]["output"] == messages.BY_ID["n01"]["plain"].upper()
    assert h("file")["ok"] is False and h("decoder", slot=1, name="hex")["ok"] is False
    assert game.game.tally["attempts"] == 1


def test_a_wrong_reading_costs_nothing_and_shows_what_it_gives():
    fresh()
    h("jump", id="n01")
    h("decoder", slot=1, name="bits")
    for i in benches.readable_index(messages.BY_ID["n01"]):
        h("read", i=i, letter="A", all=False)
    v = h("file")
    assert v["verdict"]["kind"] == "wrong" and v["totals"]["decoded"] == 0 and v["bench"]["output"].startswith("AA AAAAAA")
    assert game.game.wrong == {"n01": 1} and v["tally"]["attempts"] == 1
    v = h("clear")
    assert "·" in v["bench"]["output"]
    assert solve("n01")["verdict"]["kind"] == "filed"


def test_a_decoder_that_does_not_fit_says_so_and_counts_nothing():
    fresh()
    h("jump", id="n01")
    v = h("decoder", slot=1, name="hex")
    assert not v["ok"] and v["bench"]["output"] == "" and not v["bench"]["reading"]
    assert h("file")["ok"] is False and game.game.tally["attempts"] == 0
    v = h("decoder", slot=1, name="shift")
    assert not v["ok"] and v["bench"]["output"] == ""


def test_bad_requests_change_nothing():
    fresh()
    h("jump", id="n01")
    before = game.get_state()
    for request in ({"action": "jump", "id": "zz"}, {"action": "band", "band": 9}, {"action": "band", "band": True}, {"action": "tune", "pos": "40"},
                    {"action": "decoder", "slot": 3, "name": "bits"}, {"action": "decoder", "slot": 2, "name": "mirror"},
                    {"action": "decoder", "slot": 1, "name": "magic"}, {"action": "setting", "slot": 1, "shift": 3},
                    {"action": "read", "i": 999, "letter": "A"}, {"action": "read", "i": 0, "letter": "AB"}):
        assert json.loads(game.handle(json.dumps(request)))["ok"] is False, request
    assert game.get_state() == before
    assert json.loads(game.handle("not json")) == {"error": "bad request"}
    assert "error" in h("dance")
