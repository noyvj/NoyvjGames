"""L-25: opt-in Hardcore mode. Typed answers wherever a plot has a typed form, accents always count, no hint cards or
slip undo, and an achievement for a whole week answered under it. A per-device setting; the progress is saved."""
import json


def _vocab_plots(module, sequence=1):
    return [p for p in module.state.row_plots(sequence)]


def _prefs(module):
    values = {}
    module.pref_get = lambda key, default=None: values.get(key, default)
    module.pref_set = lambda key, value: values.__setitem__(key, str(value))
    return values


def _answer(game_env, plot):
    module = game_env.module
    module.open_practice(plot.plot_id)
    question = module.current_question
    if question["mode"] == "typed":
        game_env.elements["practice-answer-input"].value = question["answer"]
        module.on_submit_typed()
    else:
        module.submit_answer(question["answer"])
    return question


def test_the_mode_is_off_by_default_and_never_changes_a_normal_game(progressive_env):
    module = progressive_env.module
    assert module.HARDCORE is False
    seed = module.state.plots[0]
    assert module.wants_typed(seed) is False  # a never-watered plot starts as multiple choice


def test_hardcore_asks_typed_questions_even_for_a_brand_new_plot(progressive_env):
    module = progressive_env.module
    module.set_hardcore(True)
    typed = 0
    for plot in _vocab_plots(module)[:30]:
        assert module.wants_typed(plot) is True
        module.open_practice(plot.plot_id)
        typed += module.current_question["mode"] == "typed"
    assert typed >= 15  # the plots with a typed form are typed; only the rest fall back


def test_accents_always_count_under_hardcore_whatever_the_accent_setting(progressive_env):
    module = progressive_env.module
    question = {"mode": "typed", "answer": "café", "topic_type": "vocab", "variant": "en_to_fr_typed", "plot_id": "x"}
    module.ACCENT_SENSITIVE = False
    assert module.check_answer(question, "cafe", tier=module.TIER_STRICT, accent_sensitive=False) is True
    module.set_hardcore(True)
    assert module.check_answer(question, "cafe", tier=module.TIER_STRICT, accent_sensitive=False) is False
    assert module.check_answer(question, "café", tier=module.TIER_STRICT, accent_sensitive=False) is True


def test_hint_cards_and_the_slip_undo_are_off_under_hardcore(progressive_env):
    module = progressive_env.module
    plot = module.state.plots[0]
    plot.fail_run = module.LEECH_FAIL_RUN_LIMIT
    module.open_practice(plot.plot_id)
    assert progressive_env.elements["practice-leech"].hidden is False
    module.set_hardcore(True)
    module.render()
    assert progressive_env.elements["practice-leech"].hidden is True
    assert module.can_forgive_slip() is False


def test_the_grammar_deep_dive_is_hidden_under_hardcore(progressive_env):
    module = progressive_env.module
    grammar = next(p for p in module.state.plots if p.topic_type == "grammar" and module.grammar_deep_dive(p))
    module.open_practice(grammar.plot_id)
    assert progressive_env.elements["practice-deepdive-button"].hidden is False
    module.set_hardcore(True)
    module.render()
    assert progressive_env.elements["practice-deepdive-button"].hidden is True


def test_correct_answers_in_the_practice_panel_count_only_while_hardcore_is_on(progressive_env):
    module = progressive_env.module
    first, second = module.state.row_plots(1)[:2]
    _answer(progressive_env, first)
    assert module.hardcore_done == set()
    module.set_hardcore(True)
    _answer(progressive_env, second)
    assert module.hardcore_done == {second.plot_id}
    module.practice_open = False
    third = module.state.row_plots(1)[2]
    module.water_plot(third)  # an answer outside the practice panel and Review (a minigame) does not count
    assert third.plot_id not in module.hardcore_done


def test_a_missed_answer_under_hardcore_counts_nothing_and_demotes_nothing(progressive_env):
    module = progressive_env.module
    module.set_hardcore(True)
    plot = module.state.row_plots(1)[0]
    module.open_practice(plot.plot_id)
    stage = plot.stage
    if module.current_question["mode"] == "typed":
        progressive_env.elements["practice-answer-input"].value = "zzzz"
        module.on_submit_typed()
    else:
        module.submit_answer(next(c for c in module.current_question["choices"] if c != module.current_question["answer"]))
    assert module.hardcore_done == set()
    assert plot.stage == stage


def test_a_whole_week_earns_the_achievement_and_it_shows_in_the_panel(progressive_env):
    module = progressive_env.module
    module.set_hardcore(True)
    plots = module.state.row_plots(1)
    assert module.hardcore_week_progress()[0] == 0
    assert module.HARDCORE_ACHIEVEMENT_ID not in module.achievement_ids_earned()
    module.practice_open = True
    for plot in plots[:-1]:
        module.water_plot(plot)
    assert module.hardcore_week_progress() == (len(plots) - 1, len(plots))
    module.achievements_open = True
    module.render()
    text = " ".join(n.innerText for n in progressive_env.elements["achievements-panel"].descendants())
    assert f"Next: A week under Hardcore ({len(plots) - 1} of {len(plots)})" in text
    module.water_plot(plots[-1])
    assert module.HARDCORE_ACHIEVEMENT_ID in module.achievement_ids_earned()
    assert module.get_state()["achievements_earned"][-1] == module.HARDCORE_ACHIEVEMENT_ID
    module.render()
    text = " ".join(n.innerText for n in progressive_env.elements["achievements-panel"].descendants())
    assert "A week under Hardcore" in text and "Next: A week under Hardcore" not in text


def test_switching_off_keeps_the_progress_and_changes_no_save_key_when_nothing_was_done(progressive_env):
    module = progressive_env.module
    assert "hardcore_done" not in module.get_state()
    module.set_hardcore(True)
    module.practice_open = True
    plot = module.state.row_plots(1)[0]
    module.water_plot(plot)
    module.set_hardcore(False)
    assert module.hardcore_done == {plot.plot_id}
    data = json.loads(json.dumps(module.get_state()))
    assert data["hardcore_done"] == [plot.plot_id]
    module.hardcore_done.clear()
    module.load_state(data)
    module.load_state(data)
    assert module.hardcore_done == {plot.plot_id}


def test_bad_hardcore_values_in_a_save_are_dropped(progressive_env):
    module = progressive_env.module
    good = module.state.plots[0].plot_id
    data = module.get_state()
    data["hardcore_done"] = [good, "nope", 5, good]
    module.load_state(data)
    assert module.hardcore_done == {good}
    data["hardcore_done"] = "garbage"
    module.load_state(data)
    assert module.hardcore_done == set()


def test_the_panel_lists_the_rules_and_switches_the_mode(progressive_env):
    module = progressive_env.module
    prefs = _prefs(module)
    progressive_env.elements["hardcore-toggle-button"].dispatch("click", None)
    text = " ".join(n.innerText for n in progressive_env.elements["hardcore-panel"].descendants())
    assert "no multiple-choice fallback" in text and "Accents always count" in text and "switch it off at any moment" in text
    switch = next(n for n in progressive_env.elements["hardcore-panel"].descendants() if n.id == "hardcore-switch-button")
    assert switch.innerText.startswith("Hardcore mode: off")
    switch.dispatch("click", None)
    assert module.HARDCORE is True and prefs["champ-hardcore"] == "1"
    module.HARDCORE = False
    module.load_hardcore_pref()
    assert module.HARDCORE is True  # the per-device pref is read back at start
