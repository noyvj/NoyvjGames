"""The hint ladder: nudge, hint, answer; only when asked, free, and worked out for the message on the bench. Easy opens two at once; Hard has no answer."""

import game
import hints
import messages
import pytest
from helpers import fresh, h, solve


@pytest.fixture(autouse=True)
def normal():
    h("difficulty", level="normal")
    yield
    h("difficulty", level="normal")


def open_all():
    fresh()
    for band in range(4):
        for msg in messages.in_band(band)[:messages.OPEN_AT]:
            assert solve(msg["id"])["verdict"]["kind"] == "filed", msg["id"]


def test_the_three_rungs_open_one_press_at_a_time():
    fresh()
    assert h("hint")["ok"] is False
    v = h("jump", id="n01")
    assert v["hint"]["rung"] == 0 and v["hint"]["can_ask"] and not v["hint"]["nudge"]
    v = h("hint")
    assert "bits" in v["hint"]["nudge"] and not v["hint"]["hint"] and v["bench"]["steps"] == []
    v = h("hint")
    assert "Bits to letters" in v["hint"]["hint"] and [s["name"] for s in v["bench"]["steps"]] == ["bits"] and v["bench"]["reading"]
    v = h("hint")
    assert v["hint"]["answer"] == "The first word is IS." and v["bench"]["output"].startswith("IS ··") and not v["hint"]["can_ask"]
    assert h("hint")["ok"] is False and v["tally"]["hints"] == 3 and v["totals"]["hints"] == 3


def test_a_hint_puts_cipher_decoders_on_the_bench_with_blank_settings_and_the_answer_fills_them():
    open_all()
    h("jump", id="c07")
    h("hint")
    v = h("hint")
    assert [(s["name"], s["shift"]) for s in v["bench"]["steps"]] == [("rail", 0), ("shift", 0)]
    assert v["bench"]["output"] != messages.plain_upper(messages.BY_ID["c07"])
    v = h("hint")
    assert "Shift wheel at 9." in v["hint"]["answer"] and v["bench"]["steps"][1]["shift"] == 9
    assert v["bench"]["output"] == messages.plain_upper(messages.BY_ID["c07"])


def test_a_hint_keeps_the_readings_already_written():
    fresh()
    h("jump", id="n01")
    h("decoder", slot=1, name="bits")
    h("read", i=3, letter="A", all=False)
    h("hint")
    h("hint")
    h("hint")
    assert game.game.benches["n01"]["read"][3] == "A"


@pytest.mark.parametrize("msg", messages.ALL, ids=lambda m: m["id"])
def test_every_message_has_a_nudge_a_hint_and_an_answer(msg):
    assert len(hints.nudge_text(msg, [])) > 30 and "Use step 1" in hints.hint_text(msg) and "first word is" in hints.answer_text(msg)
    assert hints.first_word(msg)
    if msg["key_from"]:
        source = messages.BY_ID[msg["key_from"]]
        assert source["title"] in hints.nudge_text(msg, [source["id"]])
        assert "not decoded yet" in hints.nudge_text(msg, [])
        assert source["title"] not in hints.nudge_text(msg, [])


def test_easy_opens_two_rungs_at_once_and_hard_has_no_answer():
    fresh()
    h("difficulty", level="easy")
    h("jump", id="n01")
    v = h("hint")
    assert v["hint"]["rung"] == 2 and v["hint"]["nudge"] and v["hint"]["hint"] and v["tally"]["hints"] == 1
    fresh()
    h("difficulty", level="hard")
    h("jump", id="n01")
    h("hint")
    v = h("hint")
    assert v["hint"]["max"] == 2 and not v["hint"]["can_ask"] and h("hint")["ok"] is False
    assert h("difficulty", level="brutal")["ok"] is False
    assert "difficulty" not in game.get_state()


def test_hints_are_saved_per_message_and_vanish_once_filed():
    fresh()
    h("jump", id="n01")
    h("hint")
    state = game.get_state()
    assert state["rungs"] == {"n01": 1}
    game.load_state(state)
    assert h("open")["hint"]["nudge"]
    v = solve("n01")
    assert v["hint"]["shown"] is False and not v["hint"]["nudge"]
