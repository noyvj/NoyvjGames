from grid_rules import boss_for_round
from grid_state import GridState


def test_boss_for_round_returns_none_before_interval():
    assert boss_for_round(0) is None
    assert boss_for_round(7) is None


def test_boss_for_round_cycles_correctly():
    expected_ids = ["heatwave", "polar_vortex", "dry_summer", "heatwave"]
    for i, round_num in enumerate([8, 16, 24, 32]):
        boss = boss_for_round(round_num)
        assert boss is not None
        assert boss["id"] == expected_ids[i]


def test_fresh_state_boss_fields():
    state = GridState()
    assert state.boss_rounds_enabled is False
    assert state.bosses_beaten == 0
    assert state.last_boss_message == ""


# ---- GC-10 steps 2-8: the helpers, the round, saves, markup, text, button, browser ------------------------------------
import copy  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402

from .pagefiles import page_text  # noqa: E402


def _quiet_advance(state):
    state.advance_round(rng=lambda: 1.0, age_rng=lambda: 1.0, weather_rng=lambda: 0.5)


def test_hydro_penalty_only_in_a_dry_summer_boss_round(game_env):
    s = game_env.state
    s.round_number = 24
    s.plant_counts["hydro"] = 4
    s.boss_rounds_enabled = True
    assert s.effective_capacity_for_revenue() == 80.0
    s.boss_rounds_enabled = False
    assert s.effective_capacity_for_revenue() == 160.0


def test_spike_this_and_next_round(game_env):
    s = game_env.state
    s.boss_rounds_enabled = True
    s.round_number = 8
    assert s.boss_spike() == 20
    s.round_number = 7
    assert s.boss_next_round()["id"] == "heatwave"
    assert s.boss_this_round() is None
    s.round_number = 8
    s.boss_rounds_enabled = False
    assert s.boss_this_round() is None


def test_disabled_boss_round_changes_nothing(game_env):
    s = game_env.state
    s.round_number = 8
    s.plant_counts["nuclear"] = 2
    _quiet_advance(s)
    assert s.bosses_beaten == 0
    assert s.demand == 110


def test_beating_and_missing_a_boss_round(game_env):
    s = game_env.state
    s.boss_rounds_enabled = True
    s.round_number = 8
    s.funds = 0
    s.plant_counts["nuclear"] = 2
    _quiet_advance(s)
    assert s.funds == 390.0
    assert s.bosses_beaten == 1
    assert s.demand == 110  # the spike lasted one round
    assert "Heatwave" in s.last_boss_message


def test_missing_a_boss_round_costs_nothing(game_env):
    t = game_env.state
    t.boss_rounds_enabled = True
    t.round_number = 8
    t.funds = 0
    t.plant_counts["nuclear"] = 1
    _quiet_advance(t)
    assert t.funds == 200.0
    assert t.bosses_beaten == 0
    assert "nothing is lost" in t.last_boss_message


def test_dry_summer_needs_the_hydro(game_env):
    s = game_env.state
    s.boss_rounds_enabled = True
    s.round_number = 24
    s.funds = 0
    s.plant_counts["hydro"] = 4
    _quiet_advance(s)
    assert s.funds == 160.0 and s.bosses_beaten == 0
    s.round_number = 24
    s.demand = 100
    s.funds = 0
    s.plant_counts["hydro"] = 5
    _quiet_advance(s)
    assert s.bosses_beaten == 1


def test_boss_fields_save_only_when_set_and_round_trip(game_env):
    m = game_env.module
    fresh = m.get_state()
    assert not {"boss_rounds_enabled", "bosses_beaten", "last_boss_message"} & set(fresh)
    s = game_env.state
    s.boss_rounds_enabled, s.bosses_beaten, s.last_boss_message = True, 2, "x"
    data = m.get_state()
    s.boss_rounds_enabled, s.bosses_beaten, s.last_boss_message = False, 0, ""
    for _ in range(2):
        m.load_state(copy.deepcopy(data))
        assert (m.state.boss_rounds_enabled, m.state.bosses_beaten, m.state.last_boss_message) == (True, 2, "x")
    m.load_state(copy.deepcopy(fresh))
    assert (m.state.boss_rounds_enabled, m.state.bosses_beaten, m.state.last_boss_message) == (False, 0, "")
    bad = copy.deepcopy(fresh)
    bad.update({"bosses_beaten": "abc", "last_boss_message": 5, "boss_rounds_enabled": "yes"})
    m.load_state(bad)
    assert (m.state.boss_rounds_enabled, m.state.bosses_beaten, m.state.last_boss_message) == (False, 0, "")


def test_boss_markup_and_pc_config():
    html = page_text("index.html")
    assert 'id="boss-toggle-button"' in html and 'id="boss-display"' in html
    config = json.loads((Path(__file__).resolve().parents[1] / "pc-config.json").read_text(encoding="utf-8"))
    assert "#boss-display" in config["zones"]["side"]
    game_group = next(g for g in config["toolbar"]["menu"] if g["heading"] == "Game")
    assert "boss-toggle-button" in game_group["ids"]


def test_boss_text_and_button(game_env):
    m = game_env.module
    m.render()
    assert game_env.elements["boss-display"].hidden is True
    assert game_env.elements["boss-toggle-button"].innerText == "Boss rounds: OFF"
    game_env.elements["boss-toggle-button"].dispatch("click", None)
    assert game_env.state.boss_rounds_enabled is True
    assert game_env.elements["boss-display"].innerText == "Next boss round: round 8 (Heatwave)."
    assert game_env.elements["boss-toggle-button"].innerText == "Boss rounds: ON"
    game_env.state.round_number = 7
    m.render()
    assert game_env.elements["boss-display"].innerText.startswith("Next round is a boss round: Heatwave.")
    game_env.state.round_number = 8
    m.render()
    text = game_env.elements["boss-display"].innerText
    assert text.startswith("BOSS ROUND: Heatwave.") and "Demand this round: 120." in text
    game_env.elements["boss-toggle-button"].dispatch("click", None)
    assert game_env.state.boss_rounds_enabled is False
    assert game_env.elements["boss-display"].hidden is True
