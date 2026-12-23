"""LA-13 / GI-4: the Region Atlas, four starting regions chosen before round 1."""


def _play(region, rounds, m):
    """The default Budget Autopilot plan: services to half of capacity, the rest on housing, 40 funds kept back."""
    for _ in range(rounds):
        for _ in range(25):
            total = region.total_capacity()
            share = region.capacity["services"] / total if total else 0.0
            kind = "services" if share < 0.5 else "housing"
            if region.funds - 40 < m.INVEST_COST[kind] or not region.invest(kind):
                break
        region.advance_round()


def test_each_atlas_region_starts_with_its_own_numbers(game_env):
    m = game_env.module
    r = m.RegionState()
    assert r.apply_atlas("border_junction") is True
    assert (r.funds, r.total_arrivals, r.background_severity, r.base_income) == (250.0, 30.0, 3.0, 50.0)
    assert r.apply_atlas("post_industrial") is True
    assert r.funds == m.CRISIS_START_FUNDS and r.capacity["infrastructure"] == 18.0 and r.base_income == 45.0
    assert r.total_invested() == 0.0  # the buildings it starts with were not bought
    assert r.apply_atlas(None) is True
    assert (r.funds, r.total_capacity(), r.atlas_region, r.base_income) == (300.0, 0.0, None, 50.0)


def test_an_atlas_start_is_only_before_round_one_and_anything_bought(game_env):
    m = game_env.module
    r = m.RegionState()
    r.invest("housing")
    assert r.apply_atlas("coastal_port") is False and r.atlas_region is None
    later = m.RegionState()
    later.advance_round()
    assert later.apply_atlas("coastal_port") is False
    assert m.RegionState().apply_atlas("atlantis") is False


def test_atlas_and_crisis_start_replace_each_other(game_env):
    m = game_env.module
    r = m.RegionState()
    r.set_crisis_start(True)
    r.apply_atlas("border_junction")
    assert r.crisis_start_enabled is False and r.atlas_region == "border_junction"
    r.apply_atlas("coastal_port")
    assert r.set_crisis_start(True) is True
    assert r.atlas_region is None and r.base_income == 50.0 and r.total_capacity() == 0


def test_the_income_follows_the_region(game_env):
    m = game_env.module
    coastal, home = m.RegionState(), m.RegionState()
    coastal.apply_atlas("coastal_port")
    coastal.background_severity = home.background_severity = 0.0
    coastal.capacity["infrastructure"] = 0.0
    coastal.advance_round()
    home.advance_round()
    assert coastal.funds - home.funds == 15.0


def test_every_region_clears_with_the_default_autopilot_plan(game_env):
    m = game_env.module
    for atlas_id in [None] + [a["id"] for a in m.ATLAS_REGIONS]:
        r = m.RegionState()
        r.apply_atlas(atlas_id)
        _play(r, m.ATLAS_CLEAR_ROUND, m)
        assert r.thriving_round is not None and r.thriving_round <= m.ATLAS_CLEAR_ROUND, atlas_id


def test_the_atlas_region_is_saved_only_when_chosen(game_env):
    m = game_env.module
    assert "atlas_region" not in m.get_state()
    game_env.region.apply_atlas("mountain_valley")
    state = m.get_state()
    assert state["atlas_region"] == "mountain_valley"
    m.load_state(state)
    assert game_env.region.atlas_region == "mountain_valley" and game_env.region.base_income == 40.0
    m.load_state({**state, "atlas_region": "nowhere"})
    assert game_env.region.atlas_region is None and game_env.region.base_income == 50.0


def test_choose_atlas_from_the_level_select(game_env):
    m = game_env.module
    ok, message = m.choose_atlas("coastal_port")
    assert ok is True and message.startswith("Coastal Port:")
    m.on_atlas_start("home")
    assert game_env.region.atlas_region is None
    assert game_env.elements["atlas-status"].innerText.startswith("Home region.")
    game_env.advance_round()
    ok, message = m.choose_atlas("mountain_valley")
    assert ok is False and "New Game" in message and game_env.region.atlas_region is None


def test_a_clear_is_the_first_thriving_round_by_round_fifteen(game_env):
    m = game_env.module
    game_env.region.thriving_round = 9
    assert m.atlas_cleared_now(9) == "home" and m.atlas_cleared_now(10) is None
    game_env.region.atlas_region = "border_junction"
    assert m.atlas_cleared_now(9) == "border_junction"
    game_env.region.thriving_round = 16
    assert m.atlas_cleared_now(16) is None
