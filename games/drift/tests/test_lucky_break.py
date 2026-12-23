"""GI-16: the opt-in Lucky Break windfalls from a seeded schedule."""


def _toggle(game_env):
    return game_env.module.handle_action("toggle:lucky")


def _first_of(m, kind, start_id=None):
    return next(r for r in range(2, 400) if m.lucky_break_for(start_id, r) == kind)


def test_the_schedule_is_fixed_and_rare(game_env):
    m = game_env.module
    rounds = [r for r in range(1, 101) if m.lucky_break_for(None, r)]
    assert rounds == [r for r in range(1, 101) if m.lucky_break_for(None, r)]
    assert len(rounds) == 10 and 1 not in rounds
    assert [(r - 1) // m.LUCKY_SPACING for r in rounds] == list(range(10))


def test_off_by_default_and_turning_it_on_tags_the_run(game_env):
    m = game_env.module
    for _ in range(12):
        game_env.advance_round()
    assert game_env.region.lucky_last is None and m.assisted_run is False
    assert _toggle(game_env).startswith("Lucky Break is on")
    assert m.assisted_run is True


def test_a_donation_adds_funds_and_a_volunteer_wave_adds_free_housing(game_env):
    m = game_env.module
    region = game_env.region
    _toggle(game_env)
    donation, volunteers = _first_of(m, "donation"), _first_of(m, "volunteers")
    seen = {}
    while region.round_number < max(donation, volunteers):
        before = (region.funds, region.capacity["housing"], region.lucky_homes)
        game_env.advance_round()
        if region.lucky_last and region.lucky_last[0] == region.round_number:
            seen[region.round_number] = before
    assert volunteers in seen and donation in seen and region.lucky_homes >= 1
    assert region.capacity["housing"] == region.lucky_homes * m.CAPACITY_PER_INVESTMENT["housing"]
    assert region.total_invested() == 0


def test_the_line_is_shown_in_the_round_it_arrives(game_env):
    m = game_env.module
    _toggle(game_env)
    first = next(r for r in range(2, 40) if m.lucky_break_for(None, r))
    while game_env.region.round_number < first:
        game_env.advance_round()
    assert "Lucky Break:" in game_env.elements["legacy-capacity"].innerHTML
    game_env.advance_round()
    assert "Lucky Break:" not in game_env.elements["legacy-capacity"].innerHTML


def test_the_save_keeps_it_and_the_replay_matches(game_env):
    m = game_env.module
    _toggle(game_env)
    for _ in range(25):
        game_env.invest("services")
        game_env.advance_round()
    assert m.replay_matches(game_env.region)
    state = m.get_state()
    assert state["systems"]["lucky"] is True
    homes = game_env.region.lucky_homes
    game_env.region.__init__()
    assert m.load_state(state)
    assert game_env.region.lucky_enabled and game_env.region.lucky_homes == homes
    assert m.load_state({**state, "systems": {"lucky_homes": "many"}}) and game_env.region.lucky_homes == 0
