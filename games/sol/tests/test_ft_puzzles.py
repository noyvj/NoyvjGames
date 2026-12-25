"""R4-PS-25 mystery signals and R4-PS-27 orbit sums."""
import json


def test_a_signal_needs_all_three_readings_and_gives_a_small_bonus(game_env):
    m = game_env.module
    act = lambda a, x: json.loads(m.ft_action("signals", a, x))["ok"]
    assert act("name", "Earth:machine") is False
    for i in range(3):
        assert act("check", f"Earth:{i}")
    assert act("name", "Earth:vent") is False and act("name", "Earth:machine") is True
    assert m.factor("yield", "Earth") == 1.02
    assert len({c[2] for c in m.CAUSES.values()}) == len(m.CAUSES)


def test_sums_are_whole_and_a_right_answer_adds_stock(game_env):
    m = game_env.module
    for n in range(200):
        question, answer = m.sum_number(n)
        assert answer > 0 and "{" not in question
    assert json.loads(m.ft_action("sums", "answer", "nonsense"))["ok"] is False
    _q, answer = m.sum_number(0)
    assert json.loads(m.ft_action("sums", "answer", str(answer)))["ok"] is True
    assert game_env.earth["resource_count"] == 20 and m.get_state()["sum_bonus"] == 20
