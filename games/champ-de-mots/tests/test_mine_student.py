"""R4-PN-3, the visiting student (champ_mine_student.py)."""


def test_every_word_has_a_plot_and_english(game_env):
    module = game_env.module
    plots = [module.plot_for_fr(word[0]) for word in module.WORDS]
    assert all(plot is not None and plot.items[0].get("en") for plot in plots)
    assert len({plot.plot_id for plot in plots}) == len(module.WORDS)


def test_mastered_words_come_first_and_every_hint_counts_once(game_env):
    module, state = game_env.module, game_env.state
    module.show_tool("student")
    assert module.teachable()[1] == "starter"
    plot = module.plot_for_fr("une pomme")
    plot.stage = "automated"
    assert module.teachable() == ([[w[0] for w in module.WORDS].index("une pomme")], "mastered")
    for count, (kind, _label) in enumerate(module.STUDENT_HINTS, start=1):
        module.next_word()
        module.render()
        assert module.teach_hint(kind) and not module.teach_hint(kind)
        module.render()
        assert "student-said" in game_env.elements
        assert module.practice_ledger["student"]["correct"] == count
    assert plot.last_reviewed is None
    assert module.student["taught"] == [plot.plot_id] and module.student["count"] == 3
    saved = module.get_state()
    module.load_state({"version": 1, "current_day": 0, "plots": {}})
    assert module.student["count"] == 0
    module.load_state(saved)
    assert module.student["count"] == 3
