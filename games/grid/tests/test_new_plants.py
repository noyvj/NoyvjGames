"""GC-5: new plant types unlocked by the career tree's New technology branch, each with its own cost, capacity and catch."""
import copy

from .test_compare_runs import _Click

ALL = ("tech_gas_capture", "tech_offshore_wind", "tech_geothermal", "tech_smr", "tech_green_hydrogen")


def _open(game_env, funds=5000):
    s = game_env.state
    s.perks = set(ALL)
    s.funds = funds
    return s


def _quiet(state):
    state.advance_round(rng=lambda: 1.0, age_rng=lambda: 1.0)


def test_nothing_changes_without_the_unlocks_and_nothing_extra_is_saved(game_env):
    g = game_env.module
    s = game_env.state
    assert not s.build_new_plant("offshore_wind")
    assert s.total_capacity() == 0 and s.new_capacity() == 0 and s.new_emissions() == 0
    saved = g.get_state()
    assert not {"new_plants", "new_built", "smr_fresh_round", "smr_fresh_count", "new_plant_message"} & set(saved)
    g.render()
    assert "locked" in game_env.elements["newplants-body"].innerHTML


def test_the_five_nodes_are_their_own_tree_branch(game_env):
    g = game_env.module
    nodes = [n for n in g.CAREER_TREE["nodes"] if n["branch"] == "technology"]
    assert [n["id"] for n in nodes] == list(ALL)
    assert {n["id"]: n["requires"] for n in nodes}["tech_green_hydrogen"] == ["tech_offshore_wind"]
    assert [g.NEW_PLANTS[t]["perk"] for t in g.NEW_PLANT_ORDER] == [
        "tech_offshore_wind", "tech_geothermal", "tech_smr", "tech_gas_capture", "tech_green_hydrogen"]


def test_offshore_wind_learns_and_counts_as_renewable(game_env):
    g = game_env.module
    s = _open(game_env)
    assert s.new_cost("offshore_wind") == 170
    assert s.build_new_plant("offshore_wind")
    assert round(s.new_cost("offshore_wind"), 1) == 161.5
    assert s.total_capacity() == 30 and s.fossil_share() == 0 and s.renewable_unlocked
    assert g.renewable_capacity_share() == 1.0
    assert s.funds == 5000 - 170


def test_offshore_wind_swings_with_the_weather_only_when_weather_is_on(game_env):
    s = _open(game_env)
    s.build_new_plant("offshore_wind")
    assert s._effective_capacity_before_boss(None) == 30
    s.weather_variability_enabled = True
    seen = set()
    for round_number in range(1, 30):
        s.round_number = round_number
        s._effective_capacity_before_boss(lambda: 0.5)
        seen.add(round(s.last_weather_renewable_actual, 2))
        assert 30 * 0.65 <= s.last_weather_renewable_actual <= 30 * 1.35
    assert len(seen) > 10


def test_geothermal_has_three_drilling_sites(game_env):
    s = _open(game_env)
    for _ in range(3):
        assert s.build_new_plant("geothermal")
    assert not s.build_new_plant("geothermal")
    assert "drilling sites" in s.new_build_blocker("geothermal")
    assert s.total_capacity() == 90


def test_small_reactors_get_cheaper_and_arrive_a_round_late(game_env):
    s = _open(game_env)
    assert s.new_cost("smr") == 140
    s.build_new_plant("smr")
    assert round(s.new_cost("smr"), 1) == 128.8
    assert s.total_capacity() == 45 and s.effective_capacity_for_revenue() == 0
    _quiet(s)
    assert s.effective_capacity_for_revenue() == 45
    assert s.fossil_share() == 0 and s.emissions_this_round() == 0


def test_gas_with_capture_is_fossil_with_a_fifth_of_the_emissions(game_env):
    s = _open(game_env)
    s.build_new_plant("gas_capture")
    assert s.fossil_share() == 1.0
    assert round(s.emissions_this_round(), 1) == 6.0  # a plain 15-capacity gas plant makes 22.5
    assert s.primary_emissions_source() == "gas"


def test_green_hydrogen_only_runs_as_far_as_renewables_fuel_it(game_env):
    s = _open(game_env)
    s.build_new_plant("offshore_wind")
    s.build_new_plant("green_hydrogen")
    assert s.hydrogen_output() == 15 and s.total_capacity() == 45
    s.plant_counts["wind"] = 3
    assert s.hydrogen_output() == 30 and s.total_capacity() == 96


def test_running_costs_are_paid_each_round_and_never_go_below_zero(game_env):
    s = _open(game_env)
    s.build_new_plant("offshore_wind")
    before = s.lifetime_maintenance_spend
    _quiet(s)
    assert s.lifetime_maintenance_spend == before + 6
    assert "6 funds" in s.new_plant_message
    s.funds = 0
    s.demand = 0
    _quiet(s)
    assert s.funds >= 0


def test_retiring_refunds_half_the_current_price_so_there_is_no_profit_loop(game_env):
    s = _open(game_env, 1000)
    s.build_new_plant("smr")
    assert s.retire_new_plant("smr")
    assert s.funds < 1000 and s.total_capacity() == 0 and s.smr_fresh_count == 0
    assert not s.retire_new_plant("smr")


def test_a_new_plant_counts_as_having_started_the_run(game_env):
    s = _open(game_env)
    assert s.unstarted()
    s.build_new_plant("geothermal")
    assert not s.unstarted() and not s.apply_scenario("standard")


def test_new_plants_save_and_load_and_bad_values_are_cleaned(game_env):
    g = game_env.module
    s = _open(game_env)
    s.build_new_plant("geothermal")
    s.build_new_plant("smr")
    saved = copy.deepcopy(g.get_state())
    g._start_new_run()
    assert g.load_state(saved) is not False
    assert game_env.state.new_plants == {"offshore_wind": 0, "geothermal": 1, "smr": 1, "gas_capture": 0, "green_hydrogen": 0}
    saved["new_plants"] = {"geothermal": 99, "smr": -4, "offshore_wind": "x", "mystery": 2}
    g.load_state(saved)
    assert game_env.state.new_plants["geothermal"] == 3 and game_env.state.new_plants["smr"] == 0
    assert game_env.state.new_plants["offshore_wind"] == 0 and "mystery" not in game_env.state.new_plants


def test_not_sold_in_challenges_and_no_replay_code_once_used(game_env):
    g = game_env.module
    s = _open(game_env)
    s.challenge = next(iter(g.CHALLENGES))
    assert not s.build_new_plant("smr") and "challenges" in s.new_build_blocker("smr")
    s.challenge = None
    s.build_new_plant("smr")
    _quiet(s)
    code, reason = g.make_code()
    assert code is None and "new technology" in reason


def test_the_panel_builds_and_retires(game_env):
    g = game_env.module
    s = _open(game_env)
    g.render()
    body = game_env.elements["newplants-body"]
    assert "Build Geothermal (180)" in body.innerHTML
    body.dispatch("click", _Click("build-geothermal"))
    assert s.new_plants["geothermal"] == 1
    assert game_env.elements["newplants-summary"].innerText == "New technology: 1 plant"
    body.dispatch("click", _Click("retire-geothermal"))
    assert s.new_plants["geothermal"] == 0
    body.dispatch("click", _Click("build-nothing"))
    g.render()
    assert "New tech" not in g.schematic_svg()
    body.dispatch("click", _Click("build-smr"))
    assert "New tech x1" in g.schematic_svg()
