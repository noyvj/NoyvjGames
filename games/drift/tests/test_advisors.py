"""GI-3: Advisors. Three specialists the player can hire (visible, deterministic, nothing drawn), each with a small passive
bonus, a salary, and a cooldown special move; letting one go refunds half and never resets the cooldown."""
import json

from systems_helpers import acts_in, click_act


def test_nobody_is_hired_at_the_start_and_nothing_changes(game_env):
    region = game_env.region
    assert region.advisors == [] and region.advisor_payroll() == 0.0
    assert region.coverage_bonus() == 0.0
    funds = region.funds
    game_env.advance_round()
    assert region.funds == funds + 50.0
    assert "advisors" not in json.dumps(game_env.module.get_state())


def test_the_panel_lists_all_three_with_a_hire_button_each(game_env):
    html = game_env.elements["advisors-body"].innerHTML
    for name in ("Housing Planner", "Language Teacher", "Logistics Chief"):
        assert name in html
    assert acts_in(game_env, "advisors-body") == [
        "advisor:hire:housing_planner", "advisor:hire:language_teacher", "advisor:hire:logistics_chief",
    ]
    assert "Surge Build" in html and "Crash Course" in html and "Supply Run" in html


def test_hiring_costs_the_fee_and_a_poor_region_cannot_hire(game_env):
    region = game_env.region
    click_act(game_env, "advisors-body", "advisor:hire:housing_planner")
    assert region.advisors == ["housing_planner"] and region.funds == 260.0
    region.funds = 10.0
    game_env.module.render()
    assert acts_in(game_env, "advisors-body") == ["advisor:special:housing_planner", "advisor:fire:housing_planner"]
    assert game_env.module.advisor_action("hire:logistics_chief") == ""
    assert game_env.module.advisor_action("hire:nobody") == ""


def test_all_three_can_be_hired_and_the_passives_apply(game_env):
    region = game_env.region
    region.funds = 500.0
    for advisor_id in ("housing_planner", "language_teacher", "logistics_chief"):
        assert region.hire_advisor(advisor_id) is True
    assert region.hire_advisor("housing_planner") is False  # already hired
    assert region.coverage_bonus() == 3.0
    region.capacity["services"] = 40.0
    region.total_arrivals = 200.0
    assert region.integration_this_round() == 40.0 * 0.3 * 1.08
    funds = region.funds
    income = 50.0 * (1 - region.strain_fraction()) + 4.0 - 3 * 2.0  # logistics bonus minus three salaries
    contribution = region.integration_contribution()
    region.advance_round()
    assert round(region.funds - funds, 6) == round(income + contribution, 6)


def test_surge_build_halves_every_housing_purchase_for_the_round_then_cools_down(game_env):
    region = game_env.region
    region.hire_advisor("housing_planner")
    funds = region.funds
    assert region.use_advisor_special("housing_planner") is True
    region.invest("housing")
    region.invest("housing")
    assert region.funds == funds - 20.0  # two purchases at half price
    region.invest("services")
    assert region.funds == funds - 40.0  # services is full price
    assert region.use_advisor_special("housing_planner") is False  # cooling down
    assert region.advisor_rounds_to_ready("housing_planner") == 4
    game_env.advance_round()
    assert region.round_discount == {}  # the discount ends with the round
    for _ in range(3):
        game_env.advance_round()
    assert region.use_advisor_special("housing_planner") is True  # ready again 4 rounds after the use


def test_crash_course_integrates_waiting_people_at_once(game_env):
    region = game_env.region
    region.hire_advisor("language_teacher")
    region.total_arrivals, region.integrated_population = 30.0, 0.0
    assert region.use_advisor_special("language_teacher") is True
    assert region.integrated_population == 10.0
    region.advisor_ready["language_teacher"] = 0
    region.total_arrivals, region.integrated_population = 3.0, 0.0
    region.use_advisor_special("language_teacher")
    assert region.integrated_population == 3.0  # never more than are waiting


def test_supply_run_pays_funds_now(game_env):
    region = game_env.region
    region.hire_advisor("logistics_chief")
    game_env.module.render()
    funds = region.funds
    click_act(game_env, "advisors-body", "advisor:special:logistics_chief")
    assert region.funds == funds + 25.0
    assert "ready in 6 rounds" in game_env.elements["advisors-body"].innerHTML


def test_letting_one_go_refunds_half_and_keeps_the_cooldown(game_env):
    region = game_env.region
    region.hire_advisor("logistics_chief")
    region.use_advisor_special("logistics_chief")
    game_env.module.render()
    funds = region.funds
    click_act(game_env, "advisors-body", "advisor:fire:logistics_chief")
    assert region.advisors == [] and region.funds == funds + 20.0
    assert region.hire_advisor("logistics_chief") is True  # rehire any time
    assert region.use_advisor_special("logistics_chief") is False  # the cooldown did not reset
    assert region.fire_advisor("housing_planner") is False  # never hired


def test_reset_this_round_undoes_hiring_and_specials(game_env):
    region = game_env.region
    game_env.module._reset_undo_state()
    region.hire_advisor("housing_planner")
    region.use_advisor_special("housing_planner")
    assert game_env.module.reset_round() is True
    assert region.advisors == [] and region.funds == 300.0 and region.round_discount == {}
    assert region.advisor_ready == {}


def test_the_advisors_ride_the_save_and_old_saves_load(game_env):
    region = game_env.region
    region.hire_advisor("language_teacher")
    region.use_advisor_special("language_teacher")
    state = json.loads(json.dumps(game_env.module.get_state()))
    assert state["systems"]["advisors"] == {"hired": ["language_teacher"], "ready": {"language_teacher": 6}}
    region.advisors, region.advisor_ready = [], {}
    game_env.module.load_state(state)
    game_env.module.load_state(state)
    assert region.advisors == ["language_teacher"] and region.advisor_ready == {"language_teacher": 6}
    game_env.module.load_state({"round_number": 2})
    assert region.advisors == [] and region.advisor_ready == {}
    junk = {"hired": ["language_teacher", "language_teacher", "ghost", 7, "housing_planner", "logistics_chief"],
            "ready": {"housing_planner": -4, "ghost": 3, "logistics_chief": "x"}}
    game_env.module.load_state({"systems": {"advisors": junk}})
    assert region.advisors == ["language_teacher", "housing_planner", "logistics_chief"]
    assert region.advisor_ready == {}
    game_env.module.load_state({"systems": {"advisors": "junk"}})
    assert region.advisors == []
