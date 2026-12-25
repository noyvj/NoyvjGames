"""R4-PC-21: the carbon balance puzzle and its growth boost."""
import json


def test_every_flow_round_has_exactly_one_answer(game_env):
    m = game_env.module
    for number in range(1, 200, 2):
        data = m.balance_round(number)
        values = [c["value"] for c in data["cards"]]
        hits = [mask for mask in range(1, 64) if sum(v for i, v in enumerate(values) if mask >> i & 1) == data["target"]]
        assert len(hits) == 1
    assert m.balance_round(2)["answer"] == {"co2": 6, "water": 6, "oxygen": 6}
    assert m.balance_round(4)["reverse"] is True and m.balance_round(4)["sugar"] == 2


def test_solving_boosts_a_plot_and_counts(game_env):
    m = game_env.module
    game_env.tick(1)
    assert json.loads(m.balance_check("[]"))["ok"] is False and json.loads(m.balance_check("nonsense"))["ok"] is False
    game_env.select(3)
    assert json.loads(m.balance_check(json.dumps(m.balance_round(1)["answer"])))["ok"] is True
    assert m.plots[3].boost_ticks == m.BALANCE_BOOST_TICKS and json.loads(m.balance_json())["solved"] == 1
    assert json.loads(m.balance_check("[]"))["ok"] is False
    game_env.tick(10)
    assert m.plots[3].value > m.plots[4].value and m.plots[3].boost_ticks == m.BALANCE_BOOST_TICKS - 10
    state = m.get_state()
    m.reset_session()
    m.load_state(state)
    assert m.plots[3].boost_ticks == m.BALANCE_BOOST_TICKS - 10
    m.balance_next()
    assert json.loads(m.balance_json())["kind"] == "equation"
