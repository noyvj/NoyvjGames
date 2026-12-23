"""G-8: challenge codes. A position from an earlier round goes into the shared run code; a friend takes over from it with their
own game set aside. Bad codes change nothing, viewing never touches the save, and the position that arrives plays like the
original."""

import hashlib
import json
import sys
import zlib

import pytest
import run_code

from .fakes import FakeStorage

MANAGED = ("region", "region_b", "region_c")


def _play(env, rounds, invest=True):
    for i in range(rounds):
        if invest:
            env.invest("preserve" if i % 2 else "output")
            env.invest_secondary("b", "monitor")
            env.invest_secondary("c", "output")
        env.advance_round()


def _hash(env):
    return hashlib.sha256(json.dumps(env.module.get_state(), sort_keys=True).encode()).hexdigest()


def _numbers(env):
    m = env.module
    return [
        (r.round_number, r.funds, dict(r.capacity), r.temperature, r.counterfactual_temperature, r.melt_started_round)
        for r in (m.region, m.region_b, m.region_c, m.region_d)
    ]


def _close(got, want):
    for (rn, funds, cap, temp, cf, melt), (rn2, funds2, cap2, temp2, cf2, melt2) in zip(got, want):
        assert (rn, cap, melt) == (rn2, cap2, melt2)
        assert funds == pytest.approx(funds2, abs=0.02)
        assert temp == pytest.approx(temp2, abs=0.01)
        assert cf == pytest.approx(cf2, abs=0.01)


def _code(env, round_number):
    code, problem = env.module.make_code(round_number)
    assert code and not problem, problem
    return code


def _take(env, code):
    env.elements["share-code"].value = code
    env.elements["share-take-button"].dispatch("click", None)


def test_no_round_can_be_handed_over_on_a_fresh_game(game_env):
    m = game_env.module
    assert m.handover_rounds() == []
    assert m.make_code(1)[0] == ""
    assert "at least two rounds" in game_env.elements["share-status"].innerText
    assert game_env.elements["share-make-button"].disabled is True


def test_earlier_rounds_are_remembered_and_ten_back_is_suggested(game_env):
    m = game_env.module
    _play(game_env, 14)
    assert m.region.round_number == 15
    assert m.handover_rounds() == list(range(2, 15))
    assert m.suggested_round() == 5
    assert game_env.elements["share-make-button"].disabled is False


def test_a_code_carries_only_numbers_and_the_senders_score(game_env):
    m = game_env.module
    _play(game_env, 14)
    code = _code(game_env, 5)
    found = run_code.decode(code, "thaw")
    assert found["ok"] and found["mode"] == "takeover" and found["stats"] == [5, 15]
    assert found["score"] == round(max(0.0, m.average_saved()) * 100)
    body = json.loads(zlib.decompress(bytes(found["data"])))
    text = json.dumps(body)
    assert not any(c.isalpha() for c in text)  # numbers and brackets only


def test_the_position_a_friend_gets_is_the_one_the_sender_had_and_plays_the_same(game_env):
    m = game_env.module
    _play(game_env, 11)
    start = _numbers(game_env)          # the start of round 12
    _play(game_env, 3, invest=False)
    after = _numbers(game_env)          # round 15 with nothing bought from round 12 on
    history = list(m.region.temperature_history)
    code = _code(game_env, 12)
    real = _hash(game_env)
    _take(game_env, code)
    assert m.friend()["from"] == 12 and m.region.round_number == 12
    _close(_numbers(game_env), start)
    assert len(m.region.temperature_history) == 11
    assert m.region.temperature_history == pytest.approx(history[:11], abs=0.02)
    _play(game_env, 3, invest=False)
    _close(_numbers(game_env), after)
    assert _hash(game_env) == real      # the save still answers with the player's own game


def test_the_friends_run_is_frozen_at_the_target_round_and_reported_without_ranking(game_env):
    m = game_env.module
    _play(game_env, 9)
    code = _code(game_env, 4)
    _take(game_env, code)
    assert "took over at round 4" in m.friend_text()
    for _ in range(6):
        game_env.invest("preserve")
        game_env.invest("monitor")
        game_env.advance_round()
    assert m.region.round_number == 10 and m.friend()["result"] is not None
    text = m.friend_text()
    assert "Round 10 reached" in text and "theirs" in text
    frozen = m.friend()["result"]
    game_env.advance_round()
    assert m.friend()["result"] == frozen


def test_leaving_puts_your_own_game_back_byte_for_byte(game_env):
    m = game_env.module
    _play(game_env, 8)
    code = _code(game_env, 3)
    _play(game_env, 2)
    before, numbers = _hash(game_env), _numbers(game_env)
    log = [dict(e) for e in m.science_log]
    _take(game_env, code)
    _play(game_env, 4)
    _take(game_env, "")                  # start again from the same code
    assert m.region.round_number == 3
    game_env.elements["share-leave-button"].dispatch("click", None)
    assert m.friend() is None and m.sandbox_is_active() is False
    assert _hash(game_env) == before and _numbers(game_env) == numbers
    assert [dict(e) for e in m.science_log] == log


def test_the_shared_sandbox_button_also_leaves_a_friends_run(game_env):
    m = game_env.module
    _play(game_env, 6)
    before = _hash(game_env)
    _take(game_env, _code(game_env, 3))
    assert m.sandbox_is_active() is True
    assert m.sandbox_leave() is True
    assert m.friend() is None and _hash(game_env) == before


def test_a_friends_run_writes_nothing_and_earns_nothing(game_env):
    m = game_env.module
    _play(game_env, 8)
    code = _code(game_env, 3)
    storage = FakeStorage()
    sys.modules["js"].localStorage = storage
    earned = m.get_state()["achievements_earned"]
    _take(game_env, code)
    _play(game_env, 20)
    assert storage.writes == 0
    assert m.get_state()["achievements_earned"] == earned


def test_the_director_buttons_and_stewards_stay_out_of_a_friends_run(game_env):
    m = game_env.module
    _play(game_env, 6)
    _take(game_env, _code(game_env, 3))
    units = sum(m.region.capacity.values())
    game_env.advance_round()
    assert sum(m.region.capacity.values()) == units
    assert m.bump("soot") is False
    assert "director" not in game_env.elements["station-desk"].innerHTML


@pytest.mark.parametrize("mangle", [
    lambda c: "",
    lambda c: "hello",
    lambda c: c[:-1],
    lambda c: c[:40],
    lambda c: c.replace("RUN-THAW", "RUN-TIDE"),
    lambda c: run_code.encode({"game": "thaw", "mode": "takeover", "score": 1, "stats": [5, 9], "data": b"junk"}),
    lambda c: run_code.encode({"game": "thaw", "mode": "takeover", "score": 1, "stats": [9, 5], "data": b"junk"}),
    lambda c: run_code.encode({"game": "thaw", "mode": "takeover", "score": 1, "stats": [5, 9],
                               "data": zlib.compress(b"[" * 19000)}),
    lambda c: run_code.encode({"game": "thaw", "mode": "takeover", "score": 1, "stats": [5, 9],
                               "data": zlib.compress(b"0" * 500000)}),
    lambda c: run_code.encode({"game": "thaw", "mode": "takeover", "score": 1, "stats": [5, 9],
                               "data": zlib.compress(b"[1,24,[0,0,0,0,0,0,0],[[],[],[]]]")}),
])
def test_a_bad_code_leaves_the_game_alone(game_env, mangle):
    m = game_env.module
    _play(game_env, 9)
    good = _code(game_env, 4)
    before, numbers = _hash(game_env), _numbers(game_env)
    _take(game_env, mangle(good))
    assert m.sandbox_is_active() is False
    assert _hash(game_env) == before and _numbers(game_env) == numbers
    assert game_env.elements["share-message"].innerText


def test_a_number_out_of_range_refuses_the_whole_code(game_env):
    m = game_env.module
    _play(game_env, 9)
    found = run_code.decode(_code(game_env, 4), "thaw")
    body = json.loads(zlib.decompress(bytes(found["data"])))
    for path, value in (((3, 0, 0), -5), ((3, 1, 1), 1.5), ((3, 2, 8), 9), ((2, 0), 7), ((3, 0, 19), [])):
        bad = json.loads(json.dumps(body))
        row = bad
        for key in path[:-1]:
            row = row[key]
        row[path[-1]] = value
        code = run_code.encode({"game": "thaw", "mode": "takeover", "score": found["score"], "stats": found["stats"],
                                "data": zlib.compress(json.dumps(bad).encode())})
        challenge, problem = m.read_code(code)
        assert challenge is None and problem, path


def test_long_runs_still_fit_and_keep_their_shape(game_env):
    m = game_env.module
    _play(game_env, 120)
    code = _code(game_env, 110)
    assert len(code) <= run_code.MAX_DATA_INPUT_LEN
    history = list(m.region.temperature_history)[:109]
    challenge, problem = m.read_code(code)
    assert challenge, problem
    got = challenge["regions"][0][1]
    assert len(got) == 109
    assert got[-3:] == pytest.approx(history[-3:], abs=0.01) and got[0] == pytest.approx(history[0], abs=0.01)


def test_difficulty_loadout_and_long_game_travel_with_the_position(game_env):
    m = game_env.module
    m.set_long_game(True)
    assert m.set_difficulty("severe") and m.choose_loadout("scout")
    _play(game_env, 6)
    code = _code(game_env, 3)
    real_difficulty = m.difficulty
    _take(game_env, code)
    assert (m.difficulty, m.long_game, m.loadout) == ("severe", True, "scout")
    assert m.region.loadout_dampening == 0.04
    m.sandbox_leave()
    assert m.difficulty == real_difficulty


def test_special_modes_cannot_be_handed_over(game_env):
    m = game_env.module
    assert m.set_hold_the_line(True)
    _play(game_env, 4)
    assert m.handover_rounds() == []
    assert "cannot be handed over" in m.share_status_text()


def test_a_loaded_save_forgets_remembered_rounds_and_a_rewind_trims_them(game_env):
    m = game_env.module
    _play(game_env, 6)
    saved = m.get_state()
    assert m.handover_rounds()
    m.load_state(saved)
    assert m.handover_rounds() == []
    _play(game_env, 4)
    rounds = m.handover_rounds()
    assert m.undo_last_round()
    assert m.handover_rounds() == [n for n in rounds if n < m.region.round_number]
    assert m.handover_rounds()


def test_loading_a_save_during_a_friends_run_leaves_it_first(game_env):
    m = game_env.module
    _play(game_env, 6)
    saved = m.get_state()
    _take(game_env, _code(game_env, 3))
    m.load_state(saved)
    assert m.friend() is None and m.sandbox_is_active() is False
    assert m.region.round_number == 7
