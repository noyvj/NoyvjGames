"""I-2: the Scenario Builder."""

import json


def _code(m, **choices):
    indexes = [choices.get(field[0], field[4]) for field in m.SCENARIO_FIELDS]
    return m.encode_scenario(indexes)


def test_a_code_round_trips_and_a_typo_is_refused(game_env):
    m = game_env.module
    code = _code(m, housing=2, severity_rate=3, horizon=2)
    fields = m.decode_scenario(code)
    assert fields["housing"] == 20 and fields["severity_rate"] == 2.0 and fields["horizon"] == 150
    assert m.scenario_code(f" {code.lower()} ") == code
    wrong = code[:3] + ("3" if code[3] != "3" else "4") + code[4:]
    assert m.decode_scenario(wrong) is None and m.decode_scenario("SC-ZZZZZZ-2") is None
    assert m.encode_scenario([9, 0, 0, 0, 0, 0]) is None and m.encode_scenario("x") is None


def test_starting_one_sets_the_numbers_and_tags_the_run(game_env):
    m = game_env.module
    region = game_env.region
    ok, message = m.build_scenario(json.dumps([1, 2, 0, 5, 4, 0]))
    assert ok and message.startswith("Custom scenario SC-")
    assert region.capacity["housing"] == 10 and region.capacity["services"] == 20 and region.base_income == 80
    assert region.severity_rate() == 3.0 and region.total_invested() == 0 and m.assisted_run is True
    before = region.background_severity
    game_env.advance_round()
    assert abs((region.background_severity - before) - 3.0 * m.BACKGROUND_SEVERITY_RISE_PER_ROUND) < 1e-9


def test_a_custom_run_earns_nothing(game_env):
    m = game_env.module
    m.build_scenario(json.dumps([4, 4, 4, 5, 0, 0]))
    for _ in range(12):
        game_env.invest("services")
        game_env.advance_round()
    assert m.achievement_ids_earned() == []
    assert m._collect_after_round(12) == []
    assert m.bank_legacy(60) is None


def test_it_cannot_start_late_or_from_nonsense(game_env):
    m = game_env.module
    assert m.build_scenario("[1]") == (False, "Those choices are not available.")
    assert not m.start_scenario("hello")[0]
    game_env.advance_round()
    ok, message = m.start_scenario(_code(m))
    assert not ok and "before round 1" in message


def test_the_save_keeps_it_and_the_horizon_is_reported(game_env):
    m = game_env.module
    code = _code(m, income=4)
    m.start_scenario(code)
    for _ in range(50):
        game_env.advance_round()
    assert m.note_horizon(50).startswith("Scenario horizon reached")
    assert "At the horizon" in m.scenario_status_text()
    state = m.get_state()
    game_env.region.__init__()
    m.assisted_run = False
    assert m.load_state(state)
    assert m.current_scenario_code() == code and game_env.region.base_income == 70 and m.assisted_run is True


def test_the_replay_matches_a_custom_run(game_env):
    m = game_env.module
    m.start_scenario(_code(m, severity_rate=4))
    for _ in range(10):
        game_env.invest("services")
        game_env.advance_round()
    assert m.replay_matches(game_env.region)
