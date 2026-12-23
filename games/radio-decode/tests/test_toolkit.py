"""The Toolkit shelf: handed over, not discovered; a card fills once a message is filed with its decoder; the worked examples are true."""

import ciphers
import messages
import toolkit
from helpers import fresh, h, solve


def test_nine_cards_one_per_decoder_plus_two_step():
    assert list(toolkit.IDS) == list(ciphers.DECODERS) + ["twostep"]
    for card in toolkit.CARDS:
        assert card[1] and len(card[2]) > 20 and len(card[3]) > 40


def test_the_examples_really_decode():
    for decoder_id, _name, _line, _how, setting in toolkit.CARDS:
        text = toolkit.example(decoder_id)
        assert " reads as " in text
        if decoder_id in ciphers.CIPHERS:
            coded = text.split(" reads as ")[0]
            assert ciphers.decode_cipher(decoder_id, setting, coded) == toolkit.EXAMPLE_WORD


def test_a_card_fills_when_a_message_is_filed_with_it():
    v = fresh()
    assert not any(c["filled"] for c in v["toolkit"]) and v["totals"]["decoders"] == 0
    h("jump", id="n01")
    h("decoder", slot=1, name="bits")
    assert h("open")["totals"]["decoders"] == 0, "choosing a decoder is not yet using it"
    v = solve("n01")
    assert [c["id"] for c in v["toolkit"] if c["filled"]] == ["bits"] and v["totals"]["decoders"] == 1
    card = [c for c in v["toolkit"] if c["id"] == "bits"][0]
    assert card["how"] and card["example"]


def test_the_wheel_and_mirror_messages_of_band_three_solve_through_the_engine():
    fresh()
    for mid in [m["id"] for m in messages.in_band(0)][:6] + [m["id"] for m in messages.in_band(1)][:6]:
        assert solve(mid)["verdict"]["kind"] == "filed", mid
    for mid in ("s01", "s04"):
        v = solve(mid)
        assert v["verdict"]["kind"] == "filed", (mid, v["message"])
    assert {"bits", "hex", "morse", "shift", "mirror"} <= {c["id"] for c in v["toolkit"] if c["filled"]}


def test_the_shift_wheel_shows_what_each_setting_gives():
    fresh()
    for mid in [m["id"] for m in messages.in_band(0)][:6] + [m["id"] for m in messages.in_band(1)][:6]:
        solve(mid)
    h("jump", id="s01")
    v = h("decoder", slot=1, name="shift")
    assert v["bench"]["steps"][0]["shift"] == 0 and v["bench"]["steps"][0]["wheel"].startswith("<svg")
    v = h("setting", slot=1, shift=2)
    assert v["bench"]["output"] != messages.plain_upper(messages.BY_ID["s01"])
    assert h("file")["verdict"]["kind"] == "wrong"
    v = h("setting", slot=1, shift=3)
    assert v["bench"]["output"] == messages.plain_upper(messages.BY_ID["s01"])
    assert h("file")["verdict"]["kind"] == "filed"
