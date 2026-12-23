"""LA-13 / GI-6: three rival regions with fixed plans, a pure function of the round count."""


def test_the_rivals_open_as_simulated(game_env):
    m = game_env.module
    got = {r["id"]: m.simulate_rival(r["id"], 61, False, False) for r in m.RIVALS}
    assert {k: v.thriving_round for k, v in got.items()} == {"frugal": 6, "builder": 13, "reactive": 6}
    assert {k: v.net_positive_round for k, v in got.items()} == {"frugal": 9, "builder": 10, "reactive": 7}


def test_a_cached_rival_matches_a_fresh_one(game_env):
    m = game_env.module
    m.simulate_rival("builder", 20, False, False)
    extended = list(m.simulate_rival("builder", 40, False, False).wellbeing_log)
    m._rival_cache.clear()
    assert list(m.simulate_rival("builder", 40, False, False).wellbeing_log) == extended
    assert len(m.simulate_rival("builder", 10, False, False).wellbeing_log) == 9


def test_the_card_waits_for_round_sixty_and_ranks_by_the_opening(game_env):
    m = game_env.module
    region = game_env.region
    assert m.rivals_standings(region) is None
    region.round_number = 61
    region.thriving_round, region.net_positive_round = 6, 5
    rows = m.rivals_standings(region)
    assert [row["name"] for row in rows][:2] == ["Your region", "Reactive region"]
    assert rows[-1]["name"] == "Builder region"
    region.thriving_round = None
    assert m.rivals_standings(region)[-1]["name"] == "Your region"
    assert m.rivals_card_lines(m.rivals_standings(region))[-1] == "4. Your region: not Thriving by round 60, net positive from round 5."


def test_the_rivals_layer_draws_three_dashed_lines(game_env):
    m = game_env.module
    for _ in range(6):
        game_env.advance_round()
    svg = m.trend_graph_svg(game_env.region.strain_log, game_env.region.wellbeing_log, layers={"rivals": True},
                            rival_histories=[(r["id"], r["name"], m.simulate_rival(r["id"], game_env.region.round_number, False).wellbeing_log) for r in m.RIVALS])
    assert svg.count("trend-line--rival ") == 3 and "Frugal " in svg
    assert "trend-line--rival" not in m.trend_graph_svg(game_env.region.strain_log, game_env.region.wellbeing_log)
    game_env.elements["trend-layer-rivals-button"].dispatch("click", None)
    assert "trend-line--rival-reactive" in game_env.elements["trend-graph"].innerHTML


def test_the_card_shows_after_round_sixty(game_env):
    for _ in range(59):
        game_env.advance_round()
        assert game_env.elements["rivals-card"].hidden is True
    game_env.advance_round()  # round 60 has now been played
    card = game_env.elements["rivals-card"]
    assert card.hidden is False and "Reactive region" in card.innerHTML


def test_the_rivals_meet_the_same_seasons_as_the_player(game_env):
    m = game_env.module
    plain = m.simulate_rival("builder", 30, False, False, False)
    seasonal = m.simulate_rival("builder", 30, False, False, True)
    assert plain.seasons_enabled is False and seasonal.seasons_enabled is True
    assert plain.total_arrivals != seasonal.total_arrivals
