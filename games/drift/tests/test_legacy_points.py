"""GI-9: Legacy Points, the perk tree and Community Spaces."""

import json


def _model_region(region):
    region.capacity = {"housing": 1200.0, "services": 300.0, "infrastructure": 100.0}
    region.funds = 2000.0
    region.integrated_population = region.total_arrivals = 1000.0


def _finish(game_env, score_at_least_model=True):
    """Stand the region at the end of round 49 with a Model Region (or weak) standing, then resolve round 50."""
    region = game_env.region
    if score_at_least_model:
        _model_region(region)
    region.round_number = 50
    game_env.advance_round()


def test_a_finished_model_region_banks_points_once(game_env):
    m = game_env.module
    _finish(game_env)
    assert m.points_earned() == 2 and game_env.region.legacy_banked == 50
    game_env.advance_round()
    assert m.points_earned() == 2


def test_a_weak_region_banks_nothing(game_env):
    m = game_env.module
    _finish(game_env, score_at_least_model=False)
    assert m.points_earned() == 0 and game_env.region.legacy_banked is None


def test_reloading_the_same_run_does_not_bank_twice(game_env):
    m = game_env.module
    game_env.advance_round()
    region = game_env.region
    _model_region(region)
    region.round_number = 50
    before = m.get_state()
    game_env.advance_round()
    assert m.points_earned() == 2
    m.load_state(before)
    game_env.advance_round()
    assert m.points_earned() == 2


def test_hard_tiers_bank_more(game_env):
    m = game_env.module
    game_env.region.calendar_enabled = True
    game_env.region.accelerated_severity_enabled = True
    game_env.region.hard_mode = 2
    assert m.run_points() == 2 + 2 + 2


def test_buying_follows_the_tree_rules(game_env):
    m = game_env.module
    assert m.buy_perk("seed_fund") is False
    m.legacy["runs"]["a"] = 5
    assert m.buy_perk("welcome_reserve") is False  # needs seed_fund
    assert m.buy_perk("seed_fund") is True and m.buy_perk("welcome_reserve") is True
    assert m.points_left() == 0 and m.buy_perk("hard_1") is False
    assert m.refund_perks() is True and m.points_left() == 5


def test_perks_apply_only_before_round_one_and_tag_the_run(game_env):
    m = game_env.module
    m.legacy["runs"]["a"] = 20
    for node in ("seed_fund", "welcome_reserve", "community_spaces", "hard_1"):
        assert m.buy_perk(node)
    assert game_env.region.funds == 300.0 and not game_env.region.legacy_perks  # opt-in: nothing by itself
    assert m.legacy_action("use:on")
    assert game_env.region.funds == 340.0 and m.assisted_run is True
    assert m.legacy_action("hard:1") and game_env.region.hard_mode == 1
    assert m.legacy_action("hard:2") == ""  # not unlocked
    assert m.legacy_action("use:off") and game_env.region.funds == 300.0
    assert m.legacy_action("use:on")
    game_env.advance_round()
    assert m.legacy_action("use:off") == "" and game_env.region.legacy_perks


def test_hard_mode_brings_more_arrivals(game_env):
    m = game_env.module
    easy, hard = m.RegionState(), m.RegionState()
    hard.hard_mode = 3
    assert hard.arrivals_this_round() == easy.arrivals_this_round() * 1.6


def test_crisis_start_keeps_the_head_start(game_env):
    m = game_env.module
    r = m.RegionState()
    assert r.apply_legacy(["seed_fund"], 0)
    r.set_crisis_start(True)
    assert r.funds == m.CRISIS_START_FUNDS + 20
    r.set_crisis_start(False)
    assert r.funds == 320.0


def test_community_spaces_add_capacity_and_integration(game_env):
    m = game_env.module
    r = game_env.region
    assert r.invest_community() is False
    r.apply_legacy(["community_spaces"], 0)
    r.total_arrivals = 100.0
    assert r.invest_community() is True
    assert (r.total_capacity(), r.funds) == (6.0, 280.0)
    assert round(r.integration_this_round(), 2) == 0.6
    assert r.total_invested() == 20.0 and r.spend_by_type["community"] == 20.0
    assert m.reset_round() is True and r.community_spaces == 0.0 and r.funds == 300.0


def test_the_save_carries_perks_points_and_spaces(game_env):
    m = game_env.module
    assert "legacy" not in m.get_state() and "legacy_run" not in m.get_state()
    m.legacy["runs"]["a"] = 6
    m.buy_perk("community_spaces")
    m.legacy_action("use:on")
    game_env.region.invest_community()
    state = json.loads(json.dumps(m.get_state()))
    m.legacy["runs"].clear()
    m.legacy["owned"].clear()
    assert m.load_state(state)
    assert m.points_earned() == 6 and m.legacy["owned"] == ["community_spaces"]
    assert game_env.region.community_spaces == 6.0 and game_env.region.has_community_spaces()
    assert m.assisted_run is True


def test_a_save_without_or_with_bad_legacy_parts_loads_clean(game_env):
    m = game_env.module
    plain = m.get_state()
    game_env.region.legacy_perks = ["community_spaces"]
    game_env.region.community_spaces = 12.0
    assert m.load_state(plain)
    assert (game_env.region.legacy_perks, game_env.region.community_spaces, game_env.region.hard_mode) == ([], 0.0, 0)
    bad = {**plain, "legacy": {"runs": {"x": -3, "y": "9"}, "owned": ["hard_3"]},
           "legacy_run": {"perks": "all", "hard": 9, "spaces": 50}}
    assert m.load_state(bad)
    assert (game_env.region.hard_mode, game_env.region.community_spaces, m.points_earned()) == (0, 0.0, 0)


def test_the_panel_and_the_community_row_render(game_env):
    m = game_env.module
    m.legacy["runs"]["a"] = 8
    m.buy_perk("community_spaces")
    m.render()
    assert "Use my perks here: OFF" in game_env.elements["legacy-body"].innerHTML
    m.legacy_action("use:on")
    m.render()
    assert "Invest in Community Spaces" in game_env.elements["legacy-capacity"].innerHTML
    assert "This region uses: Community Spaces." in game_env.elements["legacy-body"].innerHTML


def test_every_hard_level_is_harder_and_can_still_reach_a_model_region(game_env):
    m = game_env.module
    pending = []
    for level in (0, 1, 2, 3):
        region = game_env.region
        region.__init__()
        region.apply_legacy([], level)
        for _ in range(m.LEGACY_RUN_ROUND):
            for _ in range(40):
                total = region.total_capacity()
                kind = "services" if total == 0 or region.capacity["services"] / total < 0.5 else "housing"
                if region.funds < 60 or not region.invest(kind):
                    break
            game_env.advance_round()
        assert region.wellbeing_score() >= m.MODEL_REGION_WELLBEING_SCORE, (level, region.wellbeing_score())
        pending.append(region.pending_population())
    assert pending == sorted(pending) and pending[3] > 2 * pending[0]
