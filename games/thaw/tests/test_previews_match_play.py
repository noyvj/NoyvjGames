"""QA-1: a preview computed on a scratch region has to say what really happens."""


def _zero(game):
    return {c: 0 for c in game.CATEGORIES}


def test_the_projection_counts_the_dampening_a_save_does_not_carry(game_env):
    game = game_env.module
    r = game.region
    r.temperature = r.counterfactual_temperature = 14.0
    r.loadout_dampening, r.station_dampening = 0.1, 0.04
    temps, _ = game.planner_projection(r, _zero(game), rounds=3)
    for expected in temps[1:]:
        r.advance_round()
        assert abs(r.temperature - expected) < 1e-9


def test_a_preset_skips_a_category_the_challenge_has_closed(game_env):
    game = game_env.module
    assert game.start_challenge("old_ways")  # Monitoring is closed
    r = game.region_b
    r.funds = 500.0
    preview = game.preset_preview_text(r, "preservation")
    assert game.apply_preset(r, "preservation")
    assert r.capacity["monitor"] == 0
    assert r.funds < game.invest_cost("preserve")
    assert f"{r.capacity['preserve']}x" in preview


def test_a_preset_preview_respects_the_unit_cap_and_what_is_already_built(game_env):
    game = game_env.module
    assert game.start_challenge("minimalist_two")  # at most seven units
    r = game.region_b
    r.funds = 500.0
    for _ in range(5):
        assert r.invest("output")
    assert "2x" in game.preset_preview_text(r, "growth")
    assert game._preset_spend(r, game._preset_weights("growth")) == 2 * game.invest_cost("output")
    game.apply_preset(r, "growth")
    assert sum(r.capacity.values()) == 7


def test_a_preset_preview_knows_which_round_it_is(game_env):
    game = game_env.module
    assert game.start_challenge("output_pivot")  # only Output until round 6
    r = game.region_b
    r.round_number, r.funds = 8, 500.0
    assert "Permafrost" in game.preset_preview_text(r, "preservation")


def test_the_replay_of_round_one_is_measured_from_where_the_region_started(game_env):
    game = game_env.module
    r = game.region
    r.start_temperature = 3.0
    r.temperature_history = [3.5, 4.0]
    assert game.replay_state_at(r, 1)[2] == 0.5
    assert game.replay_state_at(r, 2)[2] == 0.5
