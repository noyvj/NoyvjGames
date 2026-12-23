"""GC-14 coal town loyalty: retiring coal or gas dents Town Support, retraining and phased closures keep it up, a crash
means ONE round of paused building (never a loop), and it nudges the resilience score. Nothing is lost."""
import copy
import json
from pathlib import Path

from .pagefiles import page_text

QUIET = dict(rng=lambda: 1.0, age_rng=lambda: 1.0, weather_rng=lambda: 0.5)


def _coal_town(game_env, coal=4):
    s = game_env.state
    s.funds = 3000
    for _ in range(coal):
        assert s.build_plant("coal")
    return s


def test_a_run_that_never_retires_fossil_never_starts_the_meter(game_env):
    s = _coal_town(game_env)
    for _ in range(3):
        s.advance_round(**QUIET)
    assert s.town_started is False and s.town_support == 60
    data = game_env.module.get_state()
    assert not {"town_started", "town_support", "town_protest", "town_phased"} & set(data)
    assert s.town_resilience_adjust() == 0.0


def test_retiring_coal_and_gas_costs_support_and_clean_plants_do_not(game_env):
    s = _coal_town(game_env)
    s.build_plant("gas")
    s.build_plant("solar")
    s.retire_plant("solar")
    assert s.town_started is False
    s.retire_plant("coal")
    assert (s.town_started, s.town_support) == (True, 50)
    s.retire_plant("gas")
    assert s.town_support == 44


def test_phased_closures_cost_funds_and_halve_the_hit(game_env):
    s = _coal_town(game_env)
    s.toggle_town_phased()
    funds = s.funds
    s.retire_plant("coal")
    assert s.town_support == 55
    refund = s._learning_curve_cost("coal") * 0.5
    assert round(s.funds, 2) == round(funds + refund - 25, 2)


def test_retraining_raises_support_costs_more_each_time_and_is_capped(game_env):
    s = _coal_town(game_env)
    s.retire_plant("coal")
    s.retire_plant("coal")
    assert s.town_support == 40 and s.town_retrain_cost() == 60
    funds = s.funds
    assert s.fund_retraining() is True
    assert (s.town_support, s.funds, s.town_retrain_cost()) == (55, funds - 60, 80)
    s.funds = 10
    assert s.fund_retraining() is False and s.town_support == 55
    s.funds = 5000
    for _ in range(10):
        s.fund_retraining()
    assert s.town_support == 100


def test_the_meter_eases_back_toward_sixty_a_round_at_a_time(game_env):
    s = _coal_town(game_env)
    s.retire_plant("coal")
    s.advance_round(**QUIET)
    assert s.town_support == 51
    s2 = game_env.module.GridState()
    s2.funds = 500
    s2.town_started, s2.town_support = True, 60
    s2.advance_round(**QUIET)
    assert s2.town_support == 60


def test_a_crash_pauses_building_for_one_round_only_and_ends_by_itself(game_env):
    s = _coal_town(game_env, coal=5)
    for _ in range(4):
        s.retire_plant("coal")  # 60 - 40 = 20
    assert s.town_support == 20 and s.town_protest is False
    s.advance_round(**QUIET)  # crash noticed at the end of the round
    assert s.town_protest is True and s.town_protests_seen == 1
    assert "Protest" in s.build_block_reason("solar")
    funds = s.funds
    assert s.build_plant("solar") is False and s.funds == funds  # nothing is charged
    assert s.retire_plant("coal") is True or s.plant_counts["coal"] == 0  # selling still works
    s.advance_round(**QUIET)  # the protest round ends
    assert s.town_protest is False and s.town_support >= 40
    assert s.build_block_reason("solar") == ""
    assert s.build_plant("solar") is True
    s.advance_round(**QUIET)
    assert s.town_protest is False  # it does not come back by itself


def test_retraining_ends_a_protest_at_once(game_env):
    s = _coal_town(game_env, coal=5)
    for _ in range(4):
        s.retire_plant("coal")
    s.advance_round(**QUIET)
    assert s.town_protest is True
    s.funds = 1000
    assert s.fund_retraining() is True
    assert s.town_protest is False and s.build_block_reason("wind") == ""


def test_support_moves_the_resilience_score_by_up_to_five_points(game_env):
    s = _coal_town(game_env)
    s.build_plant("solar")
    s.build_plant("wind")
    base = s.resilience_score()
    s.town_started = True
    s.town_support = 100
    assert s.resilience_score() - base in (4, 5, 6)
    s.town_support = 0
    assert base - s.resilience_score() in (4, 5, 6)
    s.town_support = 50
    assert s.resilience_score() == base


def test_town_fields_save_only_when_changed_and_round_trip_validated(game_env):
    m = game_env.module
    s = _coal_town(game_env)
    s.retire_plant("coal")
    s.toggle_town_phased()
    data = m.get_state()
    assert data["town_started"] is True and data["town_support"] == 50 and data["town_phased"] is True
    s.town_support, s.town_started, s.town_phased = 60, False, False
    for _ in range(2):
        m.load_state(copy.deepcopy(data))
        assert (m.state.town_started, m.state.town_support, m.state.town_phased) == (True, 50, True)
    bad = copy.deepcopy(data)
    bad.update({"town_support": 9999, "town_started": "yes", "town_protest": 1, "town_retrainings": -4})
    m.load_state(bad)
    assert (m.state.town_support, m.state.town_started, m.state.town_protest, m.state.town_retrainings) == (100, False, False, 0)


def test_the_panel_text_buttons_and_build_buttons(game_env):
    m = game_env.module
    el = game_env.elements
    m.render()
    assert el["town-summary"].innerText == "Town support"
    assert "not tested yet" in el["town-text"].innerText and el["town-meter"].hidden is True
    assert el["town-retrain-button"].disabled is True
    s = _coal_town(game_env, coal=5)
    for _ in range(4):
        game_env.retire("coal")
    assert el["town-summary"].innerText == "Town support: 20/100 (angry)"
    el["town-phased-button"].dispatch("click", None)
    assert s.town_phased is True and el["town-phased-button"].innerText == "Phased closures: ON"
    game_env.advance_round()
    assert s.town_protest is True
    assert el["solar-build-button"].disabled is True and "Protest" in el["solar-build-button"].title
    assert "PROTEST" in el["town-text"].innerText
    assert el["town-retrain-button"].disabled is False
    el["town-retrain-button"].dispatch("click", None)
    assert s.town_protest is False and el["solar-build-button"].disabled is False


def test_markup_and_pc_config():
    html = page_text("index.html")
    for id_ in ("town-panel", "town-summary", "town-text", "town-meter", "town-retrain-button", "town-phased-button"):
        assert f'id="{id_}"' in html
    config = json.loads((Path(__file__).resolve().parents[1] / "pc-config.json").read_text(encoding="utf-8"))
    assert any(c["id"] == "pc-town-panel" and "#town-panel" in c["members"] for c in config["composites"])
