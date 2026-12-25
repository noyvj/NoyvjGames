"""R4-PN counts (champ_mine_badges.py)."""


def test_one_answer_that_waters_several_plots_is_logged_once_and_saved(game_env):
    module = game_env.module
    module.show_tool("compiler")
    module.choose_verb("finir")
    for person, ending in enumerate(module.ENDINGS["ir"]):
        module.set_rule(person, ending)
    module.run_tests()
    module.render()
    assert module.routes["found"] == {"compiler": [2, 1]}
    assert "mine-route" in game_env.elements
    saved = module.get_state()
    module.load_state({"version": 1, "current_day": 0, "plots": {}})
    assert module.routes == {"found": {}, "new": ""}
    module.load_state(saved)
    assert module.routes["found"] == {"compiler": [2, 1]}


def test_an_arcade_answer_that_credits_two_plots_counts_as_a_route(game_env):
    module = game_env.module
    core = __import__("champ_minigames_core")
    core._credit_fr(["une chemise", "un pull"], "boutique")
    assert module.routes["found"].get("boutique") == [2, 1]


def test_words_seen_only_climbs_and_saves(game_env):
    module, state = game_env.module, game_env.state
    assert module.words_seen() == 0
    module.record_practice("blitz", False)
    assert module.words_seen() == 1
    state.review(state.plots[0].plot_id, True)
    after = module.words_seen()
    assert after >= 2
    module.render()
    assert game_env.elements["mine-words"].innerText.endswith(f"{after:,}")
    saved = module.get_state()
    module.load_state({"version": 1, "current_day": 0, "plots": {}})
    assert module.words_seen() == 0
    module.load_state(saved)
    assert module.words_seen() == after


def test_completion_counts_tests_games_and_plots_up_to_a_hundred(game_env):
    module, state = game_env.module, game_env.state
    assert module.completion_percent() == 0
    module.start_proficiency_test(state.plots[0].sequence)
    runstate = __import__("champ_runstate")
    while runstate.proficiency_result is None and runstate.proficiency_index < len(runstate.proficiency_questions):
        module.submit_proficiency_answer(runstate.proficiency_questions[runstate.proficiency_index]["question"]["answer"])
        module.next_proficiency_question()
    assert module.passed_weeks == [state.plots[0].sequence]
    saved = module.get_state()
    for plot in state.plots:
        plot.stage = "automated"
    for mode in module.ARCADE_MODES:
        module.record_practice(mode, False)
    module.passed_weeks[:] = sorted({p.sequence for p in state.plots})
    assert module.completion_percent() == 100
    module.load_state({"version": 1, "current_day": 0, "plots": {}})
    assert module.passed_weeks == []
    module.load_state(saved)
    assert module.passed_weeks == [state.plots[0].sequence]
