"""H-2: the opt-in Sandbox Tuner (starting funds, production target 30-80, damage cap, investment costs)."""
import json

NORMAL = {"funds": 300, "target": 50, "cap": 2.5, "cost": 1.0}


def click(env, element_id):
    env.elements[element_id].dispatch("click", None)


def set_sliders(env, **values):
    for field, value in values.items():
        env.elements[f"tuner-{field}-input"].value = str(value)
        env.elements[f"tuner-{field}-input"].dispatch("input", None)


def tune(env, **values):
    set_sliders(env, **dict(NORMAL, **values))
    click(env, "tuner-apply-button")


def test_a_fresh_chain_is_not_custom_and_saves_no_tuning(game_env):
    assert game_env.chain.tuning is None
    assert "tuning" not in game_env.module.get_state()
    assert "Normal rules" in game_env.elements["tuner-status"].innerText


def test_the_sliders_change_the_numbers_beside_them_but_not_the_chain(game_env):
    set_sliders(game_env, funds=600, cost=0.5, cap=4.0)
    assert game_env.elements["tuner-funds-value"].innerText == "600"
    assert game_env.elements["tuner-cost-value"].innerText == "50%"
    assert game_env.elements["tuner-cap-value"].innerText == "x4.0"
    assert game_env.chain.funds == 300.0 and game_env.chain.tuning is None


def test_applying_sets_funds_target_cap_and_costs(game_env):
    tune(game_env, funds=600, target=70, cap=4.0, cost=0.5)
    chain = game_env.chain
    assert chain.tuning == {"funds": 600.0, "target": 70.0, "cap": 4.0, "cost": 0.5}
    assert (chain.funds, chain.target) == (600.0, 70.0)
    assert chain.unit_cost("repair") == 10 and chain.unit_cost("recycle") == 15
    assert chain.unit_cost("trade") == max(1, round(game_env.module.TRADE_LINK_COST * 0.5))
    game_env.advance_cycle()
    assert chain.total_produced == 70.0
    assert "custom chain" in game_env.elements["production-display"].innerText
    assert "Custom chain" in game_env.elements["mode-status"].innerText


def test_buying_uses_the_scaled_price_and_the_buttons_follow(game_env):
    tune(game_env, cost=0.5)
    game_env.invest_circularity("repair")
    assert game_env.chain.funds == 300.0 - 10
    assert "(10)" in game_env.elements["repair-invest-button"].innerText
    game_env.chain.funds = 9.0
    game_env.module.render()
    assert game_env.elements["repair-invest-button"].disabled is True
    game_env.chain.funds = 10.0
    game_env.module.render()
    assert game_env.elements["repair-invest-button"].disabled is False


def test_the_damage_cap_changes_the_ceiling_of_the_cost_multiplier(game_env):
    tune(game_env, cap=4.0)
    chain = game_env.chain
    chain.total_extracted = 10_000.0
    assert chain.extraction_cost_multiplier() == 4.0
    assert "x4.00" in game_env.elements["damage-ceiling-note"].innerText
    chain.tuning = None
    assert chain.extraction_cost_multiplier() == 2.5


def test_out_of_range_values_change_nothing(game_env):
    chain = game_env.chain
    for bad in ({"funds": 5000, "target": 50, "cap": 2.5, "cost": 1.0}, {"funds": 300, "target": 10, "cap": 2.5, "cost": 1.0},
                {"funds": 300, "target": 50, "cap": 9, "cost": 1.0}, {"funds": 300, "target": 50, "cap": 2.5, "cost": 0.1},
                {"funds": "x", "target": 50, "cap": 2.5, "cost": 1.0}, {"funds": 300}, None):
        assert chain.set_tuning(bad) is False
        assert chain.tuning is None and chain.funds == 300.0


def test_normal_values_clear_the_tuning(game_env):
    tune(game_env, funds=500)
    assert game_env.chain.tuning is not None and game_env.chain.funds == 500.0
    tune(game_env)  # everything back to the normal numbers
    assert game_env.chain.tuning is None and game_env.chain.funds == 300.0


def test_the_reset_button_returns_to_the_chain_size_rules(game_env):
    click(game_env, "chain-size-short-button")
    tune(game_env, funds=700, target=80)
    assert game_env.elements["chain-size-short-button"].disabled  # the tuner owns the target now
    click(game_env, "chain-size-long-button")
    assert game_env.chain.size == "short" and game_env.chain.target == 80.0
    click(game_env, "tuner-reset-button")
    assert game_env.chain.tuning is None
    assert (game_env.chain.funds, game_env.chain.target) == (300.0, 30.0)
    assert game_env.elements["tuner-funds-input"].value == "300.0"


def test_it_locks_after_a_purchase_and_after_the_first_cycle(game_env):
    game_env.invest_circularity("repair")
    tune(game_env, funds=900)
    assert game_env.chain.tuning is None
    assert game_env.elements["tuner-apply-button"].disabled
    assert "only open before" in game_env.elements["tuner-status"].innerText


def test_a_custom_chain_is_left_out_of_records_cards_and_career_counts(game_env):
    m = game_env.module
    tune(game_env, funds=1000, target=30)
    game_env.chain.funds = 5000.0
    for _ in range(6):
        game_env.invest_circularity("recycle")
    game_env.advance_cycle()
    assert game_env.chain.is_loop_closed()
    assert m.career_best == {} and m.career_speed == set() and m.career_plates == set() and m.career_closed_categories == set()
    assert m.founder_stats() == (0, 0, 0)
    game_env.reset_chain()
    assert m.career_counts == {"cycles": 0, "chains_closed": 0}
    assert m.chains_completed_count == 0
    record = m.past_chains[-1]
    assert record["custom"] is True and "custom rules" in m.past_chain_line(1, record)


def test_a_custom_chain_earns_no_difficulty_achievements(game_env):
    m = game_env.module
    game_env.chain.funds = 5000.0
    for _ in range(11):
        game_env.invest_circularity("recycle")
    assert "loop_closed" in m.achievement_ids_earned()
    game_env.reset_chain()
    tune(game_env, funds=1000)
    for _ in range(11):
        game_env.invest_circularity("recycle")
    game_env.chain.funds = 5000.0
    assert game_env.chain.is_loop_closed()
    earned = m.achievement_ids_earned()
    assert "loop_closed" not in earned and "first_fix" not in earned


def test_the_tuning_round_trips_through_a_save(game_env):
    m = game_env.module
    tune(game_env, funds=450, target=65, cap=3.5, cost=1.2)
    game_env.advance_cycle()
    saved = json.loads(json.dumps(m.get_state()))
    assert saved["tuning"] == {"funds": 450.0, "target": 65.0, "cap": 3.5, "cost": 1.2}
    game_env.reset_chain()
    m.load_state(saved)
    assert game_env.chain.tuning == saved["tuning"] and game_env.chain.target == 65.0
    assert game_env.elements["tuner-funds-input"].value == "450.0"
    assert m.load_report == []


def test_a_bad_saved_tuning_loads_as_the_normal_rules_and_is_reported(game_env):
    m = game_env.module
    saved = json.loads(json.dumps(m.get_state()))
    for bad in ({"funds": 300, "target": 500, "cap": 2.5, "cost": 1.0}, "yes", {"funds": 450}, [1, 2]):
        saved["tuning"] = bad
        m.load_state(saved)
        assert game_env.chain.tuning is None and game_env.chain.target == 50.0
        assert ("Sandbox tuner settings", "reset") in m.load_report
    del saved["tuning"]
    m.load_state(saved)
    assert game_env.chain.tuning is None and m.load_report == []


def test_a_rewind_keeps_the_tuning(game_env):
    tune(game_env, cost=0.7)
    game_env.invest_circularity("repair")
    game_env.advance_cycle()
    game_env.module.on_rewind()
    assert game_env.chain.tuning is not None and game_env.chain.unit_cost("repair") == 14
