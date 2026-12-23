"""GE-28: critical insights (opt-in; a flawless defence at an insight event earns double knowledge; said beforehand)."""


def _tick(game_env, on):
    game_env.elements["insight-toggle"].checked = on
    game_env.elements["insight-toggle"].dispatch("change", None)


def _insight_run(m):
    """(run_number, event_index) of a run with an insight event."""
    for number in range(2, 200):
        for index in range(7):
            if m.insight_for(number, index):
                return number, index
    raise AssertionError("no insight event")


def _flawless_run(m, number, index, insight=True):
    """A run at `number` whose events are all flawless (85% mitigation against an unscaled event), with insights on."""
    run = m.RunState(run_number=number)
    run.set_insight(insight)
    run.severity_at = lambda i: 1.0  # keep every event at the typical severity so the cap really is flawless
    run.resilience_capacity = 17
    return run


def test_insight_events_are_fixed_by_the_run_number_and_about_fifteen_percent(game_env):
    m = game_env.module
    same = [m.insight_for(n, i) for n in range(1, 300) for i in range(7)]
    assert same == [m.insight_for(n, i) for n in range(1, 300) for i in range(7)]
    share = sum(1 for n in range(1, 2001) for i in range(7) if m.insight_for(n, i)) / 14000
    assert 0.12 <= share <= 0.18 and m.INSIGHT_PERCENT == 15
    assert m.insights_in_run(5, 7) == [i + 1 for i in range(7) if m.insight_for(5, i)]


def test_a_flawless_defence_at_an_insight_event_earns_double(game_env):
    m = game_env.module
    number, index = _insight_run(m)
    run = _flawless_run(m, number, index)
    for _ in range(7):
        run.resolve_next_event()
    flawless = m.flawless_count(run.event_log)
    assert flawless == 7
    insights = sum(1 for i in range(7) if m.insight_for(number, i))
    assert run.insight_count() == insights and insights >= 1
    info = run.knowledge_breakdown()
    assert info["flawless_bonus"] == 7 and info["insight_bonus"] == insights
    assert info["total"] == info["base"] + 7 + insights
    assert run.event_log[index].get("insight") is True
    plain = _flawless_run(m, number, index, insight=False)
    for _ in range(7):
        plain.resolve_next_event()
    assert plain.knowledge_breakdown()["total"] == plain.knowledge_breakdown()["base"] + 7
    assert run.knowledge_points_earned() - plain.knowledge_points_earned() == insights  # same resources, only the doubles differ


def test_a_defence_that_is_not_flawless_earns_nothing_extra(game_env):
    m = game_env.module
    number, index = _insight_run(m)
    run = m.RunState(run_number=number)
    run.set_insight(True)
    for _ in range(7):
        run.resolve_next_event()  # nothing invested: no event is flawless
    assert run.insight_count() == 0 and run.knowledge_breakdown()["insight_bonus"] == 0
    assert all("insight" not in entry for entry in run.event_log)


def test_the_option_off_means_no_insight_anywhere(game_env):
    m = game_env.module
    number, index = _insight_run(m)
    run = _flawless_run(m, number, index, insight=False)
    assert run.insight_at(index) is False
    for _ in range(7):
        run.resolve_next_event()
    assert run.insight_count() == 0


def test_the_hint_says_when_it_can_happen_before_the_event(game_env):
    m = game_env.module
    number, index = _insight_run(m)
    m.run = m.RunState(run_number=number)
    _tick(game_env, True)
    for _ in range(index):
        game_env.resolve_event()
    hint = game_env.elements["flawless-hint-display"].innerText
    assert "✨ Critical insight!" in hint and "+2 instead" in hint
    quiet = next(i for i in range(7) if not m.insight_for(number, i))
    other = m.RunState(run_number=number)
    other.set_insight(True)
    other.event_index = quiet
    assert "insight" not in m.flawless_hint_text(other)


def test_sparkle_text_after_the_event_and_in_the_knowledge_lines(game_env):
    m = game_env.module
    number, index = _insight_run(m)
    m.run = _flawless_run(m, number, index)
    m.render()
    for _ in range(index + 1):
        game_env.resolve_event()
    assert "✨ Critical insight! Double knowledge." in game_env.elements["last-event-display"].innerText
    assert "Double knowledge" in m.event_announcement(m.run.event_log[-1])
    for _ in range(7 - index - 1):
        game_env.resolve_event()
    lines = m.knowledge_breakdown_lines(m.run)
    assert any(line.startswith("✨ Critical insight!") for line in lines)
    assert "critical insight" in m.knowledge_preview_detail(m.run)


def test_a_challenge_run_ignores_insights_and_a_started_run_cannot_switch_it(game_env):
    m = game_env.module
    assert m.RunState(normalised=True, draw=2).set_insight(True) is False
    run = m.RunState(run_number=4)
    run.resolve_next_event()
    assert run.set_insight(True) is False and run.insight is False


def test_the_checkbox_blurb_lists_the_insight_events_beforehand(game_env):
    m = game_env.module
    number, index = _insight_run(m)
    m.run = m.RunState(run_number=number)
    m.render()
    assert game_env.elements["insight-blurb"].innerText.startswith("Off.")
    _tick(game_env, True)
    assert game_env.run.insight is True
    text = game_env.elements["insight-blurb"].innerText
    assert text.startswith(f"On. Run {number}: events ") and str(index + 1) in text
    assert game_env.elements["run-options-status"].innerText == "Active in this run: Critical insights."
    game_env.resolve_event()
    assert game_env.elements["insight-toggle"].disabled is True


def test_insights_round_trip_through_a_save_and_old_saves_load_without_them(game_env):
    m = game_env.module
    assert "insight" not in m.get_state()
    number, index = _insight_run(m)
    m.run = _flawless_run(m, number, index)
    for _ in range(index + 1):
        m.run.resolve_next_event()
    saved = m.get_state()
    assert saved["insight"] is True and saved["event_log"][index].get("insight") is True
    m.run = m.RunState(run_number=number)
    m.load_state(saved)
    assert game_env.run.insight is True and game_env.run.event_log[index]["insight"] is True
    saved.pop("insight")
    m.load_state(saved)
    assert game_env.run.insight is False
    saved["insight"] = 1
    m.load_state(saved)
    assert game_env.run.insight is False


def test_the_run_log_tags_a_run_played_with_insights(game_env):
    m = game_env.module
    number, index = _insight_run(m)
    m.run = m.RunState(run_number=number)
    _tick(game_env, True)
    m.runstate.highest_awarded_run = number - 1
    for _ in range(7):
        game_env.resolve_event()
    assert m.run_log_history[-1]["insight"] is True


def test_the_checkbox_is_built_and_wired(game_env):
    box = game_env.elements["insight-toggle"]
    assert box.getAttribute("type") == "checkbox" and box._listeners["change"]
    assert "insight-toggle" in game_env.module.RUN_OPTION_IDS
