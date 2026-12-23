"""GE-7: cursed seasons (up to three optional curses; each raises the knowledge a run pays out; none is ever required)."""

KEYS = ("deluge", "famine", "blindfold")


def _tick(game_env, key, on=True):
    box = game_env.elements[f"curse-{key}-toggle"]
    box.checked = on
    box.dispatch("change", None)


def test_the_catalogue_and_the_multiplier_ladder(game_env):
    m = game_env.module
    assert tuple(m.CURSES) == KEYS
    assert [m.CURSE_KNOWLEDGE_MULTIPLIER[n] for n in range(4)] == [1.0, 1.25, 1.5, 2.0]
    assert [m.curse_tier(KEYS[:n]) for n in range(4)] == ["", "Singed", "Scorched", "Cinderborn"]
    assert m.clean_curses(["famine", "bogus", "deluge", "deluge", 3]) == ("deluge", "famine")
    assert m.clean_curses("deluge") == () and m.clean_curses(None) == ()
    assert m.curse_text(["deluge", "famine"]) == "Scorched (Deluge, Famine): knowledge ×1.5"
    assert m.curse_text([]) == ""


def test_deluge_makes_every_flood_one_and_a_half_times_as_severe(game_env):
    m = game_env.module
    plain, cursed = m.RunState(run_number=3), m.RunState(run_number=3)
    assert cursed.set_curses(["deluge"]) is True
    for index, event in enumerate(cursed.schedule):
        expected = plain.severity_at(index) * (1.5 if event == "flood" else 1.0)
        assert abs(cursed.severity_at(index) - expected) < 1e-9, (index, event)
    assert "flood" in cursed.schedule
    # the preview already holds it (low <= expected <= high)
    cursed.event_index = cursed.schedule.index("flood")
    damage, _severity = m.expected_next_event_damage(cursed)
    low, high = m.expected_damage_range(cursed)
    assert low - 1e-6 <= damage <= high + 1e-6


def test_famine_halves_growth_income_and_the_button_says_so(game_env):
    m = game_env.module
    run = m.RunState()
    run.growth_capacity = 3
    assert run.growth_income() == 24
    run.set_curses(["famine"])
    assert run.growth_income() == 12
    before = run.resources
    run.resolve_next_event()
    assert abs(run.resources - (before + 12 - run.event_log[0]["damage"])) < 1e-9
    m.run = m.RunState()
    m.run.growth_capacity = 2
    m.run.set_curses(["famine"])
    m.render()
    assert game_env.elements["growth-display"].innerText == "Growth: 2 (+8 resources/event)"
    assert "+8 → +12 resources/event" in game_env.elements["growth-invest-button"].innerText


def test_blindfold_switches_early_warning_off_for_the_run_only(game_env):
    m = game_env.module
    game_env.skill_tree.knowledge_points = 20
    assert game_env.skill_tree.unlock("early_warning")
    open_run = m.RunState()
    assert abs(open_run.mitigation_fraction() - 0.10) < 1e-9
    blind = m.RunState()
    blind.set_curses(["blindfold"])
    assert blind.mitigation_fraction() == 0.0
    assert "early_warning" in game_env.skill_tree.unlocked  # the skill itself is never taken away


def test_the_multiplier_only_ever_adds_knowledge(game_env):
    m = game_env.module
    for n in range(4):
        run = m.RunState()
        run.set_curses(KEYS[:n])
        for _ in range(7):
            run.resolve_next_event()
        info = run.knowledge_breakdown()
        before = info["base"] + info["flawless_bonus"] + info["insight_bonus"]
        assert info["total"] >= before and info["total"] == before + info["curse_bonus"]
        if n == 0:
            assert info["curse_bonus"] == 0 and info["curse_multiplier"] == 1.0
    run = m.RunState()
    run.set_curses(KEYS)
    run.resources = 100  # base 5
    run.event_index = 7
    assert run.knowledge_breakdown()["base"] == 5 and run.knowledge_points_earned() == 10


def test_no_curse_means_no_change_anywhere(game_env):
    m = game_env.module
    run = m.RunState(run_number=4)
    assert run.curses == () and run.severity_modifier(0) == 1.0 and run.growth_scale() == 1.0
    assert m.knowledge_breakdown_lines(run)[-1].startswith("Total:")


def test_curses_cannot_change_once_started_and_challenge_runs_ignore_them(game_env):
    m = game_env.module
    run = m.RunState()
    run.resolve_next_event()
    assert run.set_curses(["deluge"]) is False and run.curses == ()
    assert m.RunState(normalised=True, draw=2).set_curses(["deluge"]) is False


def test_the_checkboxes_apply_to_the_run_and_describe_the_deal(game_env):
    _tick(game_env, "deluge")
    assert game_env.run.curses == ("deluge",)
    assert game_env.elements["curses-blurb"].innerText.startswith("Singed: 1 curse, knowledge ×1.25.")
    _tick(game_env, "famine")
    _tick(game_env, "blindfold")
    assert game_env.run.curses == KEYS
    assert game_env.elements["curses-blurb"].innerText.startswith("Cinderborn: 3 curses, knowledge ×2.")
    assert game_env.elements["run-options-status"].innerText == "Active in this run: Deluge curse, Famine curse, Blindfold curse."
    _tick(game_env, "famine", False)
    assert game_env.run.curses == ("deluge", "blindfold")
    game_env.resolve_event()
    assert all(game_env.elements[f"curse-{k}-toggle"].disabled for k in KEYS)


def test_a_finished_cursed_run_shows_its_tier_in_the_summary_and_past_runs(game_env):
    m = game_env.module
    _tick(game_env, "deluge")
    _tick(game_env, "famine")
    for _ in range(7):
        game_env.resolve_event()
    text = "\n".join(m.knowledge_breakdown_lines(game_env.run))
    assert "Scorched (Deluge, Famine): knowledge ×1.5: +" in text
    assert "Scorched (Deluge, Famine)" in m.run_summary_text(game_env.run)
    logged = m.run_log_history[-1]
    assert logged["curses"] == ["deluge", "famine"]
    card = m._past_run_card(0, logged, False)
    assert "Scorched (Deluge, Famine): knowledge ×1.5" in card.children[0].innerText
    game_env.start_new_run()
    assert game_env.elements["curses-blurb"].innerText.endswith("Your best so far: Scorched.")


def test_curses_round_trip_through_a_save_and_bad_values_drop_out(game_env):
    m = game_env.module
    assert "curses" not in m.get_state()
    _tick(game_env, "deluge")
    _tick(game_env, "blindfold")
    game_env.resolve_event()
    saved = m.get_state()
    assert saved["curses"] == ["deluge", "blindfold"]
    m.run = m.RunState()
    m.load_state(saved)
    assert game_env.run.curses == ("deluge", "blindfold")
    saved["curses"] = ["deluge", "bogus", 4, "deluge"]
    m.load_state(saved)
    assert game_env.run.curses == ("deluge",)
    saved.pop("curses")
    m.load_state(saved)
    assert game_env.run.curses == ()
    saved["curses"] = "deluge"
    m.load_state(saved)
    assert game_env.run.curses == ()


def test_the_checkboxes_are_built_labelled_and_wired(game_env):
    for key in KEYS:
        box = game_env.elements[f"curse-{key}-toggle"]
        assert box.getAttribute("type") == "checkbox" and box._listeners["change"]
        assert f"curse-{key}-toggle" in game_env.module.RUN_OPTION_IDS
    assert "curses-group" in game_env.elements and "curses-blurb" in game_env.elements
