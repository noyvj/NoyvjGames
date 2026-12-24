"""The core numbers of a standard run must never move when an optional run setting is off (GG-6 survey mode, GG-10 sensor
routing, GG-9 challenge ladder, GG-8 sandbox). A fixed 24-round script is played and the exact figures, and a hash of the whole
save, are compared with the values the game produced before those settings existed."""

import hashlib
import json


def _play(env):
    m = env.module
    for round_number in range(1, 25):
        if round_number % 3 == 1:
            for _ in range(2):
                env.invest("preserve")
        env.invest("monitor")
        env.invest("output")
        if round_number in (2, 9):
            env.apply_preset("b", "preservation")
        if round_number in (4, 11):
            env.apply_preset("c", "balanced")
        env.advance_round()
    return m


def _figures(env):
    m = env.module
    out = []
    for r in (m.region, m.region_b, m.region_c, m.region_d):
        out.append((repr(r.temperature), repr(r.funds), repr(r.counterfactual_temperature), dict(r.capacity)))
    return out


GOLDEN_FIGURES = [
    ("18.920176994982988", "702.0", "50.50470509659323", {"output": 22, "preserve": 16, "monitor": 23}),
    ("22.701912504902115", "105.0", "50.50470509659323", {"output": 0, "preserve": 7, "monitor": 6}),
    ("21.708554474014417", "851.0", "54.042557978837706", {"output": 9, "preserve": 7, "monitor": 8}),
    ("50.50470509659323", "36762.0", "50.50470509659323", {"output": 6126, "preserve": 0, "monitor": 0}),
]
GOLDEN_SAVE_HASH = "ac9546d4392aa5717b78a5701acfb60476c1a68e19604cb6a511bfefedd98180"


# Keys added to the save since the hash was taken: each is extra history, not a change to any old field.
ADDED_SINCE = ("carbon_ledger",)


def save_hash(state):
    old = {key: value for key, value in state.items() if key not in ADDED_SINCE}
    return hashlib.sha256(json.dumps(old, sort_keys=True).encode()).hexdigest()


def test_the_scripted_run_gives_the_same_figures_as_before(game_env):
    _play(game_env)
    assert _figures(game_env) == GOLDEN_FIGURES


def test_the_whole_save_is_byte_identical_to_before(game_env):
    _play(game_env)
    assert save_hash(game_env.module.get_state()) == GOLDEN_SAVE_HASH
