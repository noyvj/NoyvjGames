"""QA-1 code review: what belongs to the last round played (event card, round chips) after a load or undo, legacy perks
across an undo, and toasts that follow each other."""


def _play_with_event(game_env):
    """Grows a herd and advances until a farm event card is open."""
    farm = game_env.farm
    for _ in range(3):
        game_env.grow_herd()
    for _ in range(60):
        game_env.advance_round()
        if farm.event_active:
            return farm
    raise AssertionError("no farm event in 60 rounds")


def test_loading_a_save_drops_the_other_farms_event_card_and_round_chips(game_env):
    module = game_env.module
    saved = module.get_state()
    farm = _play_with_event(game_env)
    assert game_env.elements["farm-event-card"].hidden is False

    module.load_state(saved)

    assert farm.event_active is False and farm.event_data is None
    assert game_env.elements["farm-event-card"].hidden is True
    assert module.runstate.last_deltas == {}
    assert module.runstate.last_round_income is None


def test_undo_takes_the_undone_rounds_event_card_away(game_env):
    farm = _play_with_event(game_env)

    assert game_env.module.undo_last_round() is True

    assert farm.event_active is False
    assert game_env.elements["farm-event-card"].hidden is True


def test_undo_keeps_the_head_start_of_a_perk_bought_since_the_advance(game_env):
    module = game_env.module
    game_env.grow_herd()
    game_env.advance_round()
    module.runstate.legacy_points = 10
    assert module.buy_legacy_perk("mentor_methods") is True
    assert module.buy_legacy_perk("family_savings") is True
    funds_with_perks = module.runstate.farm.funds
    funds_before_advance = module.runstate.farm.undo_snapshot["funds"]

    assert module.undo_last_round() is True

    farm = module.runstate.farm
    assert module.runstate.legacy_perks == {"mentor_methods": 1, "family_savings": 1}
    assert farm.decoupling_investment["feed"] == 1
    assert farm.funds == funds_before_advance + module.FAMILY_SAVINGS_FUNDS - module.UNDO_PENALTY_FUNDS
    assert farm.funds < funds_with_perks


def test_undo_does_not_apply_an_older_perk_a_second_time(game_env):
    module = game_env.module
    module.runstate.legacy_points = 10
    assert module.buy_legacy_perk("mentor_methods") is True
    game_env.grow_herd()
    game_env.advance_round()

    assert module.undo_last_round() is True

    assert module.runstate.farm.decoupling_investment["feed"] == 1


def test_an_earlier_toasts_timer_does_not_hide_a_later_toast(game_env):
    module = game_env.module
    toast = game_env.elements["milestone-toast"]
    module._display_milestone_toast("first")
    first_timer = game_env.timers.pending[-1][0]
    module._display_milestone_toast("second")
    second_timer = game_env.timers.pending[-1][0]

    first_timer()
    assert toast.hidden is False
    second_timer()
    assert toast.hidden is True


def test_a_callout_in_the_same_round_is_added_to_the_streak_message(game_env, monkeypatch):
    module = game_env.module
    farm = game_env.farm
    real_advance = farm.advance_round

    def advance_with_both():
        real_advance()
        farm.just_streak_bonus = (3, 15)
        farm.just_hit_callout = "pressure"

    monkeypatch.setattr(farm, "advance_round", advance_with_both)
    game_env.grow_herd()
    game_env.advance_round()

    text = game_env.elements["milestone-toast-text"].innerText
    assert "Perfect-round streak of 3" in text
    assert "pressure just crossed 25%" in text
