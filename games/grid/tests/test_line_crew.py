"""R4-PG-10: line-crew robots you name and upgrade."""
from .deck_helpers import body, press, quiet_round, send


def test_hire_rename_upgrade_and_work(game_env):
    m = game_env.module
    state = game_env.state
    state.funds = 1000
    state.plant_counts["solar"] = 2
    state.plant_age["solar"] = 10.0
    press(game_env, "crew-panel", "robot-hire")
    assert state.robots == [{"name": "Spark", "level": 1}] and state.funds == 880
    send(game_env, "crew-panel", "change", "Bolt<", field="robot-name", arg="0")
    press(game_env, "crew-panel", "robot-up", "0")
    assert state.robots[0] == {"name": "Bolt<", "level": 2}
    funds = state.funds
    quiet_round(state)
    m.render()
    assert state.plant_age["solar"] == 5.0 and state.funds < funds + state.last_round_recap.get("revenue", 10 ** 6)
    assert "Bolt&lt; serviced Solar" in body(game_env, "crew-panel")
    assert m.make_code()[0] is None


def test_three_at_most_and_each_takes_a_different_type(game_env):
    m = game_env.module
    state = game_env.state
    state.funds = 5000
    for _ in range(5):
        m.hire_robot(state)
    assert [r["name"] for r in state.robots] == ["Spark", "Pliers", "Ohm"]
    state.plant_counts.update({"coal": 1, "gas": 1})
    state.plant_age.update({"coal": 9.0, "gas": 9.0})
    quiet_round(state)
    assert "Coal" in state.robot_log and "Gas" in state.robot_log and state.robot_log.count("serviced") == 2


def test_saves_clean_and_old_saves_have_none(game_env):
    m = game_env.module
    assert "robots" not in m.get_state()
    game_env.state.funds = 500
    m.hire_robot(game_env.state)
    saved = m.get_state()
    saved["robots"] = [{"name": "x" * 99, "level": 9}, "bad", {"level": 1}]
    m.load_state(saved)
    assert m.state.robots == [{"name": "x" * 20, "level": 3}]
