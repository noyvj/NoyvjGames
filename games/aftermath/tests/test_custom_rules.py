"""E-6: the opt-in custom sliders, their difficulty multiplier, and keeping such runs off every comparison."""


def _set(game_env, box=True, **values):
    elements = game_env.elements
    elements["custom-toggle"].checked = box
    for key, value in values.items():
        elements[f"custom-{key}-slider"].value = str(value)
    elements["custom-toggle"].dispatch("change", None)


def _finish(game_env):
    while not game_env.module.run.is_complete():
        game_env.resolve_event()


def test_off_by_default_and_nothing_is_saved(game_env):
    m = game_env.module
    assert m.run.tuning is None and m.run.tuning_multiplier() == 1.0
    assert "tuning" not in m.get_state()
    assert "Off" in game_env.elements["custom-blurb"].innerText
    assert game_env.elements["custom-events-slider"].disabled is True


def test_ticking_without_moving_a_slider_changes_nothing(game_env):
    m = game_env.module
    _set(game_env)
    assert m.run.tuning is None and len(m.run.schedule) == 7 and m.run.resources == 200
    assert game_env.elements["custom-resources-slider"].disabled is False


def test_the_sliders_change_the_run_and_can_be_taken_back(game_env):
    m = game_env.module
    plain_severity = m.run.severity_at(0)
    _set(game_env, events=10, resources=150, damage=150, income=6)
    run = m.run
    assert len(run.schedule) == 10 and run.schedule[7:] == run.schedule[:3]
    assert run.resources == run.starting_resources == 150
    assert run.severity_at(0) == plain_severity * 1.5
    run.invest_growth()
    assert run.growth_income() == 6
    run.undo_last_allocation()
    _set(game_env, box=False)
    assert m.run.tuning is None and len(m.run.schedule) == 7 and m.run.resources == 200
    assert m.run.severity_at(0) == plain_severity and game_env.elements["custom-events-slider"].value == "7"


def test_the_multiplier_is_shown_and_runs_the_right_way(game_env):
    m = game_env.module
    _set(game_env, resources=300, income=12)
    easy = m.run.tuning_multiplier()
    assert easy < 1 and f"\u00d7{easy:g}" in game_env.elements["custom-blurb"].innerText
    _set(game_env, resources=200, income=8, damage=150)
    assert m.run.tuning_multiplier() > 1


def test_no_setting_pays_much_more_than_a_standard_run_played_the_same_way(game_env):
    m = game_env.module
    from aftermath_custom import CUSTOM_SLIDERS, cycled, knowledge_multiplier, reference_best
    standard = reference_best(m.EVENT_SCHEDULE, 200, 1.0, 8)
    for events in (3, 7, 10, 14):
        for resources in (100, 200, 300):
            for damage in (50, 100, 200):
                for income in (4, 8, 12):
                    tuning = {"events": events, "resources": resources, "damage": damage, "income": income}
                    schedule = cycled(m.EVENT_SCHEDULE, events)
                    best = reference_best(schedule, resources, damage / 100, income)
                    assert best * knowledge_multiplier(schedule, tuning) <= standard * 1.1, tuning
    assert set(CUSTOM_SLIDERS) == {"events", "resources", "damage", "income"}


def test_a_finished_custom_run_is_tagged_scaled_and_kept_off_comparisons(game_env):
    m = game_env.module
    _set(game_env, resources=300, income=12)
    game_env.run.invest_steps("growth", "max")
    _finish(game_env)
    entry = m.run_log_history[-1]
    assert entry["tuning"]["resources"] == 300
    assert entry["comparable"] == entry["score"] * m.run.tuning_multiplier()
    assert m.run_history[-1] == entry["comparable"]
    assert entry["knowledge_earned"] == m.run.knowledge_points_earned() < round(entry["score"] / 20)
    assert m.run_mode_label(entry).startswith("Custom rules: 7 events, 300 starting resources")
    assert m.new_record_run_indexes() == set()
    assert m.ghost_run_eligible(m.run) is False and m.run_code_fields(m.run) is None
    assert "custom rules" in m.run_summary_text()
    assert any("Custom rules: difficulty" in line for line in m.knowledge_breakdown_lines(m.run))
    assert not m.achievement_progress["ever_profitable_run"]


def test_a_soft_damage_scale_does_not_hand_out_flawless_points(game_env):
    m = game_env.module
    _set(game_env, damage=50)
    game_env.resolve_event()
    event = m.run.event_log[0]
    assert event["scale"] == 0.5
    assert m.entry_is_flawless(event) is False


def test_saved_and_loaded_and_bad_values_are_a_standard_run(game_env):
    m = game_env.module
    _set(game_env, events=5, resources=260, damage=80)
    game_env.invest_resilience()
    game_env.resolve_event()
    saved = m.get_state()
    assert saved["tuning"] == {"events": 5, "resources": 260, "damage": 80, "income": 8}
    m.load_state(saved)
    assert m.run.tuning == saved["tuning"] and len(m.run.schedule) == 5
    assert m.run.resources == saved["resources"] and m.run.starting_resources == 260
    for bad in (None, "x", {"events": 99, "resources": 200, "damage": 100, "income": 8}, {"events": True}):
        m.load_state(dict(saved, tuning=bad))
        assert m.run.tuning is None and len(m.run.schedule) == 7


def test_custom_rules_with_the_boss_keep_its_two_phases_last(game_env):
    m = game_env.module
    _set(game_env, events=4)
    game_env.elements["boss-toggle"].checked = True
    game_env.elements["boss-toggle"].dispatch("change", None)
    assert len(m.run.schedule) == 6 and m.run.boss_phase_at(4) == 1
    _set(game_env, events=5)
    assert len(m.run.schedule) == 7 and m.run.boss_phase_at(5) == 1
    saved = m.get_state()
    m.load_state(saved)
    assert len(m.run.schedule) == 7 and m.run.boss


def test_a_friends_challenge_and_a_gauntlet_ignore_the_sliders(game_env):
    m = game_env.module
    value = {"events": 5, "resources": 260, "damage": 80, "income": 8}
    assert m.RunState(run_number=2, normalised=True).set_tuning(value) is False
    assert m.RunState(run_number=2, gauntlet=m.GAUNTLET_ORDER[0]).set_tuning(value) is False


def test_the_preview_range_on_run_1_follows_the_damage_scale(game_env):
    m = game_env.module
    plain = m.expected_damage_range(m.run)
    _set(game_env, damage=200)
    assert m.expected_damage_range(m.run) == (plain[0] * 2, plain[1] * 2)
