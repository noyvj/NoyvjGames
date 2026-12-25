"""CHMG-29 Gender Garden: nouns from the catalog, le and la beds, the accuracy and the save."""


def test_the_nouns_carry_the_gender_their_article_shows(game_env):
    nouns = {n["noun"]: n for n in game_env.module.garden_nouns()}
    assert len(nouns) > 180
    assert nouns["pomme"]["gender"] == "f" and nouns["livre"]["gender"] == "m"
    assert "secteur alimentaire" in nouns
    assert not any("(" in name or "/" in name for name in nouns)


def test_sorting_counts_in_the_ledger_grows_the_plant_and_tracks_each_gender(game_env):
    module = game_env.module
    module.start_garden()
    noun = module.current_noun()
    assert module.sort_noun(noun["gender"]) is True
    other = module.current_noun()
    assert module.sort_noun("f" if other["gender"] == "m" else "m") is False
    assert module.plants == {noun["noun"]: 1}
    assert module.practice_ledger["gendergarden"]["total"] == 2
    assert sum(t for _r, t in module.accuracy.values()) == 2 and sum(r for r, _t in module.accuracy.values()) == 1
    assert module.week_play[noun["seq"]] == {"gendergarden": 1}


def test_the_garden_is_saved_only_once_used_and_loads_back(game_env):
    module = game_env.module
    clean = module.get_state()
    assert "gender_garden" not in clean and "week_play" not in clean
    module.start_garden()
    module.sort_noun(module.current_noun()["gender"])
    saved = module.get_state()
    module.load_state(clean)
    assert module.plants == {} and module.week_play == {}
    module.load_state(saved)
    assert module.get_state()["gender_garden"] == saved["gender_garden"]
    assert module.get_state()["week_play"] == saved["week_play"]
    module.load_state(dict(clean, gender_garden={"plants": {"nonsense": 3}, "accuracy": {"m": [5, 1]}}, week_play={"x": 1}))
    assert module.plants == {} and module.accuracy["m"] == [0, 0] and module.week_play == {}


def test_the_panel_draws_two_beds(game_env):
    game_env.elements["gg-toggle-button"].dispatch("click", None)
    assert game_env.elements["gg-panel"].hidden is False
