"""FY-D8: the Evidence board's stray messages on planets 2 and 3 and naming their sender."""

import json

import pytest

import deduce_senders
import game
import senders
from bridge_scenes import BRIDGE_SCRIPT, bridge_scenes
from compound import react as react_compound, Tray
from bridge import react as react_bridge, Stock
from compound_scenes import COMPOUND_SCRIPT, compound_scenes

SCENES = {"compound": compound_scenes(), "bridge": bridge_scenes()}
ANSWERS = {"compound": "hungry", "bridge": "caretaker"}


def req(**kw):
    return json.loads(game.handle(json.dumps(kw)))


@pytest.fixture(autouse=True)
def fresh():
    req(action="reset")
    yield
    req(action="reset")


def reach_both():
    """Contact with planets 1 and 2 through real signals, so planet 3 is in range."""
    req(action="speak", marks="100110101111")
    req(action="speak", marks="100001011111")
    req(action="speak", planet="compound", glyph="ku")
    req(action="speak", planet="compound", glyph="tu")


def receive_all(planet):
    for _ in range(len(SCENES[planet])):
        view = req(action="next_scene", planet=planet)
    return view


def cases(view):
    return {c["id"]: c for c in view["senders"]["cases"]}


# ---- the proof ------------------------------------------------------------------------------------------
@pytest.mark.parametrize("case", ["compound", "bridge"])
def test_every_reading_the_transmissions_allow_names_the_same_one_sender(case):
    assert deduce_senders.identifiable(case, SCENES[case]) == senders.CASES[case]["answer"] == ANSWERS[case]


@pytest.mark.parametrize("case", ["compound", "bridge"])
def test_no_fragment_is_idle_and_each_wrong_sender_is_ruled_out_by_one_of_them(case):
    fragments = senders.CASES[case]["fragments"]
    for i in range(len(fragments)):
        rest = fragments[:i] + fragments[i + 1:]
        assert deduce_senders.identifiable(case, SCENES[case], rest) is None, fragments[i]
    for reading in deduce_senders.readings(case, SCENES[case]):
        failed = [set(s["id"] for s in senders.CASES[case]["senders"])
                  - set(deduce_senders.fitting(case, reading, [f])) for f in fragments]
        assert [len(f) for f in failed] == [1, 1, 1]
        assert len(set().union(*failed)) == 3


@pytest.mark.parametrize("case", ["compound", "bridge"])
def test_before_the_transmissions_settle_the_language_the_sender_is_not_settled(case):
    assert deduce_senders.identifiable(case, SCENES[case][:1]) is None


def test_fragments_are_real_messages_of_the_language_and_were_never_transmitted():
    shown = {m for _i, m in COMPOUND_SCRIPT}
    for fragment in senders.CASES["compound"]["fragments"]:
        assert fragment not in shown
        assert all(react_compound(g, Tray()).understood for g in fragment.split())
    for fragment in senders.CASES["bridge"]["fragments"]:
        assert fragment not in {m for _i, m in BRIDGE_SCRIPT}
        assert react_bridge(fragment, Stock()).understood


# ---- the board ------------------------------------------------------------------------------------------
def test_a_case_appears_with_its_planet_and_its_fragments_with_the_last_transmission():
    assert req(action="open")["senders"]["cases"] == []
    req(action="speak", marks="100110101111")
    view = req(action="speak", marks="100001011111")
    assert list(cases(view)) == ["compound", "bridge"]          # planets 2 and 3 open together (R4-PX-7)
    assert not cases(view)["compound"]["ready"] and "fragments" not in cases(view)["compound"]
    case = cases(receive_all("compound"))["compound"]
    assert case["ready"] and len(case["fragments"]) == 3 and len(case["senders"]) == 4
    assert "answer" not in case and all(set(s) == {"id", "name", "habit"} for s in case["senders"])


def test_screen_reader_names_give_places_never_letters_or_meanings():
    reach_both()
    receive_all("compound")
    view = receive_all("bridge")
    labels = [t["label"] for c in view["senders"]["cases"] for f in c["fragments"] for t in f]
    assert "thing 4" in labels and "small sign 1" in labels and "a sign of 2 parts: part 1, part 4" in labels
    for word in ("water", "grain", "fire", "big", "small thing", "plural", "negate", "ask", " ku", " p "):
        assert not any(word in label for label in labels), word


def test_a_wrong_sender_costs_nothing_and_the_right_one_is_kept():
    reach_both()
    receive_all("compound")
    view = req(action="identify", case="compound", sender="greedy")
    assert view["sender_result"]["right"] is False and view["senders"]["named"] == 0
    view = req(action="identify", case="compound", sender="hungry")
    assert view["sender_result"]["right"] is True and view["senders"]["named"] == 1
    assert cases(view)["compound"]["answer"]["name"] == "The hungry one"
    assert "sender_result" not in req(action="identify", case="compound", sender="greedy")
    assert game.get_state()["flags"]["named_compound"] is True


def test_nothing_is_judged_before_the_fragments_turn_up_or_for_junk():
    for bad in ({"case": "compound", "sender": "hungry"}, {"case": "bridge", "sender": "caretaker"},
                {"case": "pulse", "sender": "hungry"}, {"case": None, "sender": 4}, {}):
        view = req(action="identify", **bad)
        assert "sender_result" not in view and view["senders"]["named"] == 0, bad
    reach_both()
    receive_all("compound")
    assert "sender_result" not in req(action="identify", case="compound", sender="caretaker")


def test_naming_both_earns_the_achievement_and_it_survives_a_save():
    reach_both()
    receive_all("compound")
    receive_all("bridge")
    req(action="identify", case="compound", sender="hungry")
    view = req(action="identify", case="bridge", sender="caretaker")
    assert view["senders"]["named"] == view["senders"]["total"] == 2
    assert "who_is_calling" in game.get_state()["achievements_earned"]
    saved = json.loads(json.dumps(game.get_state()))
    req(action="reset")
    assert req(action="open")["senders"]["named"] == 0
    game.load_state(saved)
    view = req(action="open")
    assert view["senders"]["named"] == 2 and all(c["solved"] for c in view["senders"]["cases"])


def test_a_save_from_before_the_cases_loads_unchanged():
    old = {"version": 3, "contact": {"pulse": True, "compound": True, "bridge": False}, "flags": {"understood": True},
           "compound": {"scenes_seen": 4}, "evidence_pins": {"0": "a beacon"}, "scenes_seen": 1}
    game.load_state(old)
    view = req(action="open")
    assert view["senders"]["named"] == 0 and cases(view)["compound"]["ready"]
    assert view["evidence"]["pins"] == {"0": "a beacon"}
    assert not any(k.startswith("named_") for k in game.get_state()["flags"])
