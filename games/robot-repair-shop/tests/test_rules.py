"""The wiring model: cables, parts, faults, chains and the words for them."""

import pytest
import rules
from robot_kit import make


def two_wire(faults=None):
    return make("t", "Tess", 1, 0, 0, "s", "c", (("Hello", "wave-L"), ("Look", "tilt-R")), "10", faults)


def test_a_port_drives_the_hidden_motion_and_the_fix_is_the_inverse_of_it():
    r = two_wire()
    cables, parts = r.arrival()
    assert r.path(cables, parts, 0)[0]["result"] == ("tilt-R", False)
    assert not r.is_fixed(cables, parts)
    assert r.fix() == ([[1, 0]], [{}])
    assert r.is_fixed(*r.fix())


def test_a_mirrored_port_swaps_sides_until_the_inverter_is_in_it():
    r = two_wire({"mirror": 0})
    assert r.bays[0].signal(0, None) == ("tilt-L", False)
    assert r.bays[0].signal(0, "inverter") == ("tilt-R", False)
    assert r.bays[0].signal(1, "inverter") == ("wave-R", False)                  # an inverter in a sound port swaps it


def test_a_stuck_port_is_silent_until_the_bypass_and_a_bypass_elsewhere_changes_nothing():
    r = two_wire({"stuck": 1})
    assert r.bays[0].signal(1, None) is None and r.bays[0].signal(1, "inverter") is None
    assert r.bays[0].signal(1, "bypass") == ("wave-L", False)
    assert r.bays[0].signal(0, "bypass") == r.bays[0].signal(0, None)


def test_a_chattering_port_fires_twice_until_the_delay_buffer():
    r = two_wire({"twice": 0})
    assert r.bays[0].signal(0, None) == ("tilt-R", True) and r.bays[0].signal(0, "buffer") == ("tilt-R", False)


def test_the_bin_holds_one_part_for_each_fault():
    assert two_wire({"mirror": 0, "stuck": 1}).bin() == {"inverter": 1, "bypass": 1}


def test_a_chain_feeds_the_back_half_by_the_front_motor():
    r = make("c", "Dot", 2, 0, 0, "s", "c", (("Hello", "wave-L"), ("Look", "tilt-R"), ("Sing", "flap-L")), "012",
             back=(("step-L", "wink-R", "turn-L"), "120", {"mirror": 2}))
    cables, parts = r.arrival()
    steps = r.path(cables, parts, 0)
    assert [s["result"] for s in steps] == [("wave-L", False), ("wink-R", False)]
    assert r.path([[1, 0, 2], cables[1]], parts, 0)[1]["port"] == 1              # front swapped: hello now makes the tilt, which feeds socket 1
    assert r.is_fixed(*r.fix())
    text = rules.path_words(r, steps)
    assert "front half waves the left arm" in text and "back half winks the right eye" in text


def test_motion_words_are_words():
    assert rules.motion_words("turn-R") == "turns right"
    assert rules.motion_words("wink-L", True) == "winks the left eye twice"
    assert rules.mirrored("flap-L") == "flap-R"


@pytest.mark.parametrize("bad", [[0, 0], [0], [0, 2], [True, 0], (0, 1), "01"])
def test_is_permutation_refuses_nonsense(bad):
    assert not rules.is_permutation(bad, 2)


def test_is_permutation_accepts_a_real_one():
    assert rules.is_permutation([1, 0], 2)
