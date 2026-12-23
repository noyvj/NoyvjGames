"""GC-12 handcrafted campaign: twelve calm puzzle levels with a fixed start, a goal, par rounds and a par budget for stars.
PLANS are the best build plans a search found for each level (round by round, what to build); the tests play them on the
real engine, so every three-star par is proved reachable by planning, never by luck."""
import copy
import json
from pathlib import Path

from .pagefiles import page_text

PLANS = {
    "first_light": [["gas", "nuclear"]],
    "island": [["hydro", "hydro"], ["coal"]],
    "coal_town": [["hydro"], ["hydro", "hydro"], ["hydro"]],
    "gas_bridge": [["wind"] * 4, ["wind"] * 4],
    "hydro_valley": [["hydro", "hydro"], ["hydro", "hydro"]],
    "sunny_roofs": [["coal", "gas", "wind", "wind"], ["wind"] * 3, ["wind"] * 3],
    "nuclear_comeback": [["nuclear", "nuclear"], ["nuclear"], ["nuclear"]],
    "windy_coast": [["gas", "gas", "wind", "wind"], ["wind"] * 4, ["wind", "wind"]],
    "old_guard": [["hydro", "hydro"]],
    "steep_climb": [["coal", "hydro", "hydro"], ["hydro"], ["hydro"]],
    "weather_watch": [["gas", "gas", "hydro", "hydro"], ["hydro"]],
    "net_zero_grid": [["nuclear", "nuclear", "wind"], ["nuclear", "nuclear"], ["nuclear", "nuclear", "wind"], ["nuclear"]],
}


def test_there_are_twelve_levels_each_with_a_plan(game_env):
    m = game_env.module
    assert len(m.CAMPAIGN_ORDER) == 12 and set(PLANS) == set(m.CAMPAIGN_ORDER)
    for level in m.CAMPAIGN_LEVELS.values():
        assert level["par_rounds"] <= level["rounds"] and level["funds"] > 0 and level["goal"][0] in ("cover", "clean", "renewable")


def test_every_level_can_be_won_with_three_stars_by_its_plan(game_env):
    m = game_env.module
    for level_id in m.CAMPAIGN_ORDER:
        s = m.GridState()
        _play_state(s, level_id, PLANS[level_id])
        level = m.CAMPAIGN_LEVELS[level_id]
        assert s.campaign_result == "won", (level_id, s.campaign_message)
        assert s.campaign_won_round <= level["par_rounds"], level_id
        assert s.campaign_spend <= level["par_spend"], (level_id, s.campaign_spend)
        assert s.campaign_stars == 3, level_id


def _play_state(s, level_id, plan):
    assert s.start_campaign_level(level_id)
    for built in plan:
        for plant in built:
            assert s.build_plant(plant), (level_id, plant, s.funds, s.build_block_reason(plant))
        s.advance_round()
        if s.campaign_result:
            break


def test_stars_by_par_rounds_and_par_budget(game_env):
    m = game_env.module
    level = m.CAMPAIGN_LEVELS["first_light"]
    assert m.stars_for(level, 1, 100) == 3
    assert m.stars_for(level, level["par_rounds"], level["par_spend"]) == 3
    assert m.stars_for(level, level["par_rounds"], level["par_spend"] + 1) == 2
    assert m.stars_for(level, level["par_rounds"] + 1, 10) == 1


def test_a_slow_win_is_one_star_and_a_missed_goal_ends_the_level_without_loss(game_env):
    s = game_env.state
    s.start_campaign_level("first_light")
    for _ in range(5):
        s.build_plant("coal")
    s.advance_round()  # round 1: capacity 100, demand now 110
    assert s.campaign_result == ""
    s.advance_round()  # round 2: nothing built, still short
    for _ in range(2):
        s.build_plant("coal")
    s.advance_round()  # round 3: 140 against 130
    assert s.campaign_result == "won" and s.campaign_stars == 1 and s.campaign_won_round == 3
    t = game_env.module.GridState()
    t.start_campaign_level("first_light")
    for _ in range(6):
        t.advance_round()
    assert t.campaign_result == "ended" and "Nothing is lost" in t.campaign_message and t.campaign_stars == 0


def test_a_level_fixes_the_start_and_is_calm(game_env):
    s = game_env.state
    s.start_campaign_level("coal_town")
    assert (s.funds, s.demand, s.plant_counts["coal"], s.seed) == (250, 120, 5, "GRID-BCDFG")
    assert s.disruption_probability() == 0.0 and s.aging_breakdown_probability() == 0.0
    s.emissions = 10 ** 6
    assert s.disruption_probability() == 0.0
    t = game_env.module.GridState()
    t.start_campaign_level("steep_climb")
    assert t.steeper_demand_growth_enabled is True
    t2 = game_env.module.GridState()
    t2.start_campaign_level("weather_watch")
    assert t2.weather_variability_enabled is True


def test_banned_plants_cannot_be_built_and_say_why(game_env):
    s = game_env.state
    s.start_campaign_level("island")
    funds = s.funds
    assert s.build_plant("nuclear") is False and s.funds == funds
    assert "Nuclear cannot be built here" in s.build_block_reason("nuclear")
    assert s.build_block_reason("wind") == ""
    game_env.module.render()
    assert game_env.elements["nuclear-build-button"].disabled is True
    assert "Not allowed in this level" in game_env.elements["nuclear-build-button"].title


def test_a_level_can_only_be_chosen_before_the_first_build_and_leaving_restores_the_normal_start(game_env):
    s = game_env.state
    assert s.start_campaign_level("island") is True
    s.build_plant("wind")
    assert s.start_campaign_level("coal_town") is False and s.campaign_level == "island"
    t = game_env.module.GridState()
    t.start_campaign_level("old_guard")
    assert t.start_campaign_level("") is True
    assert (t.campaign_level, t.funds, t.demand, t.plant_counts["coal"], t.steeper_demand_growth_enabled) == ("", 500, 100, 0, False)
    assert t.start_campaign_level("nope") is False


def test_a_won_level_banks_stars_once_and_keeps_the_best(game_env):
    m = game_env.module
    s = game_env.state
    _play_state(s, "first_light", PLANS["first_light"])
    assert m.bank_campaign() is True and m.bank_campaign() is False
    assert m.runstate.career["campaign"] == {"first_light": 3}
    assert m.share_text() == "Grid campaign, level 1 First light: ★★★ in 1 round(s) (par 2), spent 240 (par 270)."
    s.campaign_banked = False
    s.campaign_stars = 1
    m.bank_campaign()
    assert m.runstate.career["campaign"]["first_light"] == 3


def test_the_career_keeps_only_valid_campaign_stars(game_env):
    m = game_env.module
    assert "campaign" not in m.validate_career({"runs": 2})
    assert m.validate_career({"campaign": {"island": 2, "nope": 3, "coal_town": 9, "first_light": True}})["campaign"] == {"island": 2}
    assert "campaign" not in m.validate_career({"campaign": [1]})


def test_a_campaign_run_never_counts_for_the_career(game_env):
    m = game_env.module
    s = game_env.state
    s.start_campaign_level("first_light")
    for _ in range(6):
        s.advance_round()
    assert m.finish_run() is None
    assert m.runstate.career["runs"] == 0


def test_state_saves_only_in_a_level_and_round_trips(game_env):
    m = game_env.module
    assert "campaign_level" not in m.get_state()
    s = game_env.state
    _play_state(s, "island", PLANS["island"])
    data = m.get_state()
    assert data["campaign_level"] == "island" and data["campaign_result"] == "won" and data["campaign_stars"] == s.campaign_stars
    m.runstate.state = m.GridState()
    for _ in range(2):
        m.load_state(copy.deepcopy(data))
        assert (m.state.campaign_level, m.state.campaign_result, m.state.campaign_stars) == ("island", "won", s.campaign_stars)
    bad = copy.deepcopy(data)
    bad.update({"campaign_level": "zzz", "campaign_result": 4, "campaign_stars": 99, "campaign_message": ["x"]})
    m.load_state(bad)
    assert (m.state.campaign_level, m.state.campaign_result, m.state.campaign_stars, m.state.campaign_message) == ("", "", 3, "")
    assert m.state.disruption_probability() == min(m.MAX_DISRUPTION_PROBABILITY, m.state.emissions / m.DISRUPTION_PROBABILITY_SCALE)


def test_the_panel_and_buttons(game_env):
    el = game_env.elements
    m = game_env.module
    m.render()
    assert el["campaign-summary"].innerText == "Campaign" and el["campaign-leave-button"].hidden is True
    assert "Twelve short levels" in el["campaign-text"].innerText
    el["campaign-level-button"].dispatch("click", None)
    assert game_env.state.campaign_level == "first_light"
    assert el["campaign-level-button"].innerText == "Level 1: First light ☆☆☆"
    assert el["campaign-summary"].innerText == "Campaign: level 1"
    assert "Cover the demand with your capacity." in el["campaign-text"].innerText
    assert el["campaign-leave-button"].hidden is False
    for plant in ("gas", "nuclear"):
        game_env.build(plant)
    game_env.advance_round()
    assert game_env.state.campaign_result == "won"
    assert el["campaign-share-text"].hidden is False and el["campaign-share-text"].innerText.startswith("Grid campaign, level 1 First light: ★★★")
    assert el["campaign-copy-button"].hidden is False
    assert el["campaign-level-button"].disabled is True
    assert m.runstate.career["campaign"]["first_light"] == 3


def test_markup_and_pc_config():
    html = page_text("index.html")
    for id_ in ("campaign-panel", "campaign-summary", "campaign-text", "campaign-level-button", "campaign-leave-button", "campaign-share-text", "campaign-copy-button"):
        assert f'id="{id_}"' in html
    config = json.loads((Path(__file__).resolve().parents[1] / "pc-config.json").read_text(encoding="utf-8"))
    assert any(c["id"] == "pc-campaign-panel" and "#campaign-panel" in c["members"] for c in config["composites"])
