"""R4-PG-17: flickers, three instruments and naming the cause."""
from .deck_helpers import body, press, quiet_round


def _to_round_five(game_env):
    state = game_env.module.state
    state.plant_counts["nuclear"] = 2
    while state.round_number < 5:
        quiet_round(state)
    return state


def test_each_cause_has_its_own_readings_and_all_three_instruments_matter(game_env):
    m = game_env.module
    triples = [row[2:5] for row in m.CAUSES]
    assert len(set(triples)) == len(m.CAUSES) == 8
    for drop in range(3):
        pairs = [tuple(v for i, v in enumerate(t) if i != drop) for t in triples]
        assert len(set(pairs)) < len(pairs), drop
    for row in m.CAUSES:
        assert row[2] in m.READINGS["volt"] and row[3] in m.READINGS["freq"] and row[4] in m.READINGS["heat"]
    assert {m.practice_cause(n) for n in range(8)} == set(m.CAUSE)


def test_no_flicker_before_round_five(game_env):
    assert game_env.module.open_flicker(game_env.module.state) == 0
    assert game_env.module.flicker_notice() == ""


def test_tracing_needs_the_instruments_and_pays_once(game_env):
    m = game_env.module
    state = _to_round_five(game_env)
    cause = m.flicker_cause(state, 5)
    m.render()
    assert "flickered in round 5" in game_env.elements["deck-notices"].innerHTML
    press(game_env, "fault-panel", "fault-check", "volt")
    m.render()
    assert "What caused it?" not in body(game_env, "fault-panel")
    for instrument in ("freq", "heat"):
        press(game_env, "fault-panel", "fault-check", instrument)
    funds = state.funds
    press(game_env, "fault-panel", "fault-name", cause)
    assert state.funds == funds + 30 and state.fault_bonus == 30 and m.open_flicker(state) == 0
    press(game_env, "fault-panel", "fault-name", cause)
    assert state.funds == funds + 30
    assert m.book_get(f"fault:cause:{cause}") == 1 and m.book_get("fault:traced") == 1
    assert m.make_code(state)[0] is None


def test_a_miss_costs_nothing_and_shrinks_the_bonus(game_env):
    m = game_env.module
    state = _to_round_five(game_env)
    cause = m.flicker_cause(state, 5)
    wrong = next(i for i in m.CAUSE if i != cause)
    funds = state.funds
    assert m.name_flicker(state, wrong) == (False, 0) and state.funds == funds
    saved = m.get_state()
    m.state = m.GridState()
    m.load_state(saved)
    assert m.wrong_names(m.state, 5) == [wrong]
    assert m.name_flicker(m.state, cause) == (True, 10)


def test_practice_fills_the_collection_without_money(game_env):
    m = game_env.module
    funds = m.state.funds
    m.render()
    for number in range(8):
        press(game_env, "fault-panel", "fault-practice")
        for instrument in ("volt", "freq", "heat"):
            press(game_env, "fault-panel", "fault-check", instrument)
        press(game_env, "fault-panel", "fault-name", m.practice_cause(number))
    assert m.book_count("fault:cause:") == 8 and m.book_get("fault:traced") == 8 and m.state.funds == funds
    assert "fault_solved" not in m.get_state()


def test_notices_can_be_switched_off(game_env):
    m = game_env.module
    _to_round_five(game_env)
    m.render()
    press(game_env, "fault-panel", "fault-quiet")
    assert m.flicker_notice() == ""
