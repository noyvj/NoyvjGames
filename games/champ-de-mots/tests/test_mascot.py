"""L-23: the scarecrow mascot. Fixed poses (calm, cheering on a run, watching weeds), outfits unlocked by achievements,
hidden with one button, no animation, nothing saved and no score touched."""


def _prefs(game_env, values):
    game_env.module.pref_get = lambda key, default=None: values.get(key, default)
    game_env.module.pref_set = lambda key, value: values.__setitem__(key, str(value))
    return values


def _html(game_env):
    return game_env.elements["mascot"].innerHTML


def _automate(game_env, count):
    module = game_env.module
    for plot in module.state.plots[:count]:
        for _ in range(6):
            module.state.review(plot.plot_id, True)
            module.state.advance_day(plot.interval_days)


def test_the_scarecrow_is_shown_by_default_in_its_calm_pose_with_a_caption(game_env):
    module = game_env.module
    module.render()
    assert game_env.elements["mascot"].hidden is False
    assert module.current_pose() == "calm"
    assert 'role="img"' in _html(game_env) and "Scarecrow, calm" in _html(game_env)
    assert "keeps watch" in _html(game_env)


def test_a_run_of_correct_answers_makes_it_cheer_and_the_caption_says_so(game_env):
    module = game_env.module
    module.combo_count = module.CHEER_COMBO
    module.render()
    assert module.current_pose() == "cheer"
    assert f"cheering: {module.CHEER_COMBO} correct in a row" in _html(game_env)
    module.combo_count = 0
    module.render()
    assert module.current_pose() == "calm"


def test_weeds_change_the_pose_and_the_caption_stays_kind(game_env):
    module = game_env.module
    module.state.plots[3].in_weeds = True
    module.render()
    assert module.current_pose() == "weeds"
    text = _html(game_env)
    assert "1 plot mixed up with a look-alike" in text and "A little water helps." in text
    for word in ("fail", "streak", "lose", "wrong"):
        assert word not in text.lower()
    module.combo_count = 5  # a cheer wins over the weeds note
    assert module.current_pose() == "cheer"


def test_outfits_unlock_with_achievements_and_a_locked_one_is_never_worn(game_env):
    module = game_env.module
    prefs = _prefs(game_env, {"champ-mascot-outfit": "straw_hat"})
    assert module.unlocked_outfits() == []
    assert module.chosen_outfit() == ""
    _automate(game_env, 25)
    assert "automated_25" in module.achievement_ids_earned()
    assert module.unlocked_outfits() == ["straw_hat"]
    assert module.chosen_outfit() == "straw_hat"
    module.render()
    assert "wearing: Straw hat" in _html(game_env)
    prefs["champ-mascot-outfit"] = "crown"  # not earned yet
    assert module.chosen_outfit() == ""


def test_every_outfit_names_a_real_achievement_and_every_pose_has_art(game_env):
    module = game_env.module
    for outfit_id, (name, achievement_id, svg) in module.OUTFITS.items():
        assert achievement_id in module.ACHIEVEMENTS_BY_ID, outfit_id
        assert name and svg.startswith("<")
        assert f"wearing: {name}" in module.scarecrow_svg("calm", outfit_id)
    assert set(module.POSES) == set(module._ARMS) == set(module._MOUTH)


def test_there_is_no_animation_in_the_art(game_env):
    module = game_env.module
    for pose in module.POSES:
        for outfit in ("", *module.OUTFIT_ORDER):
            art = module.scarecrow_svg(pose, outfit).lower()
            assert "<animate" not in art and "keyframes" not in art and "transition" not in art


def test_it_can_be_hidden_and_the_panel_lists_outfits_with_locked_ones_disabled(game_env):
    prefs = _prefs(game_env, {})
    game_env.elements["mascot-toggle-button"].dispatch("click", None)
    ids = {n.id: n for n in game_env.elements["mascot-panel"].descendants() if n.id}
    assert ids["mascot-outfit-straw_hat-button"].disabled is True
    assert "locked, earn" in ids["mascot-outfit-straw_hat-button"].innerText
    ids["mascot-show-button"].dispatch("click", None)
    assert prefs["champ-mascot"] == "0"
    assert game_env.elements["mascot"].hidden is True
    ids = {n.id: n for n in game_env.elements["mascot-panel"].descendants() if n.id}
    ids["mascot-show-button"].dispatch("click", None)
    assert game_env.elements["mascot"].hidden is False


def test_wearing_an_unlocked_outfit_from_the_panel(game_env):
    prefs = _prefs(game_env, {})
    _automate(game_env, 25)
    game_env.elements["mascot-toggle-button"].dispatch("click", None)
    button = next(n for n in game_env.elements["mascot-panel"].descendants() if n.id == "mascot-outfit-straw_hat-button")
    assert button.disabled is False
    button.dispatch("click", None)
    assert prefs["champ-mascot-outfit"] == "straw_hat"
    assert "wearing: Straw hat" in _html(game_env)


def test_the_scarecrow_changes_no_score_and_saves_nothing(game_env):
    module = game_env.module
    before_state, before_score = module.get_state(), module.practice_score()
    module.combo_count = 9
    module.state.plots[0].in_weeds = True
    module.render()
    assert module.practice_score() == before_score
    assert set(module.get_state()) == set(before_state)
