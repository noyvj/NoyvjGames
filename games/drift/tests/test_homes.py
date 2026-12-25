"""R4-DR-5: modular or permanent homes, an optional rule that splits the Housing button in two."""


def on(game_env):
    assert game_env.module.handle_action("toggle:homes")


def test_off_by_default_and_housing_is_unchanged(game_env):
    m, region = game_env.module, game_env.region
    m.render()
    assert region.cost_of("housing") == 20.0 and m.document.getElementById("homes-box").hidden
    assert m.handle_action("home:permanent") == ""
    game_env.invest("housing")
    assert region.funds == 280.0 and region.civics["modules"] == 0 and "civics" not in m.get_state()


def test_a_modular_unit_is_up_at_once_and_costs_money_every_round(game_env):
    m, region = game_env.module, game_env.region
    on(game_env)
    assert m.runstate.assisted_run
    game_env.invest("housing")
    game_env.invest("housing")
    assert region.funds == 272.0 and region.capacity["housing"] == 20.0 and region.civics["modules"] == 2
    assert "Modular units (14)" in m.document.getElementById("housing-invest-button").innerText
    assert m.module_upkeep(region) == 2.0
    game_env.advance_round()
    assert region.funds == 272.0 + 50.0 - 2.0
    assert region.total_invested() == 28.0


def test_moving_modular_capacity_away_ends_its_cost(game_env):
    m, region = game_env.module, game_env.region
    on(game_env)
    game_env.invest("housing")
    assert region.reallocate("housing", "services")
    assert m.module_upkeep(region) == 0.0


def test_permanent_homes_arrive_after_three_rounds_and_cost_nothing_to_keep(game_env):
    m, region = game_env.module, game_env.region
    on(game_env)
    assert m.handle_action("home:permanent")
    assert region.funds == 268.0 and region.capacity["housing"] == 0.0 and region.total_invested() == 32.0
    for left in (3, 2, 1):
        m.render()
        assert f"the next in {left} round" in m.document.getElementById("homes-box").innerHTML
        assert region.capacity["housing"] == 0.0
        game_env.advance_round()
    assert region.capacity["housing"] == 16.0 and region.civics["building"] == []
    assert m.module_upkeep(region) == 0.0 and region.total_invested() == 32.0


def test_reset_round_takes_both_purchases_back(game_env):
    m, region = game_env.module, game_env.region
    on(game_env)
    m.round_start_snapshot = m._take_round_start_snapshot()
    game_env.invest("housing")
    m.handle_action("home:permanent")
    assert m.reset_round()
    assert region.funds == 300.0 and region.civics["modules"] == 0 and region.civics["building"] == []
    assert region.total_invested() == 0.0 and region.civics["homes_mode"]


def test_the_what_if_replay_follows_both_kinds_even_when_switched_on_mid_run(game_env):
    m, region = game_env.module, game_env.region
    game_env.invest("housing")
    game_env.advance_round()
    on(game_env)
    game_env.invest("housing")
    m.handle_action("home:permanent")
    for _ in range(4):
        game_env.advance_round()
    assert m.replay_matches(region)
    index = next(i for i, e in enumerate(region.decision_log) if e[1] == "permanent")
    assert "Permanent homes x1" in [text for _i, text in m.scrubber_choices(region.decision_log[index][0])]


def test_the_homes_are_saved_and_old_or_damaged_saves_have_none(game_env):
    m, region = game_env.module, game_env.region
    on(game_env)
    game_env.invest("housing")
    m.handle_action("home:permanent")
    kept = dict(region.civics)
    saved = m.get_state()
    assert m.load_state(saved) and region.civics == kept
    old = dict(saved)
    del old["civics"]
    assert m.load_state(old) and not region.civics["homes_mode"] and region.civics["building"] == []
    assert m.load_state(dict(saved, civics={"homes_mode": "yes", "modules": -1, "building": [[0, 16], [3, 99], 5],
                                            "home_units": "x", "home_spend": -4}))
    assert region.civics == m.new_civics()


def test_saved_plans_and_the_autopilot_use_the_modular_price(game_env):
    m, region = game_env.module, game_env.region
    on(game_env)
    for _ in range(3):
        game_env.invest("housing")
    m.handle_action("home:permanent")
    assert m.round_purchase_counts()["housing"] == 3
