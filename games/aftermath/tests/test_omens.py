"""GE-27: lucky breaks and dark omens (opt-in; fixed by the run number; shown before the event; never a surprise)."""


def _run_with_omen(m, kind, minimum_run=2):
    """(run_number, event_index) of the first event that carries `kind`, so a test can build exactly that run."""
    for number in range(minimum_run, 400):
        for index in range(7):
            if m.omen_for(number, index) == kind:
                return number, index
    raise AssertionError(f"no {kind} found")


def _tick(game_env, on):
    game_env.elements["omens-toggle"].checked = on
    game_env.elements["omens-toggle"].dispatch("change", None)


def test_omens_are_a_fixed_function_of_the_run_and_the_event(game_env):
    m = game_env.module
    table = [(n, i, m.omen_for(n, i)) for n in range(1, 60) for i in range(7)]
    assert table == [(n, i, m.omen_for(n, i)) for n in range(1, 60) for i in range(7)]
    assert all(m.omen_for(1, i) is None for i in range(10))  # run 1 is the fixed baseline


def test_about_one_event_in_twenty_carries_an_omen_and_the_split_is_stated(game_env):
    m = game_env.module
    events = [m.omen_for(n, i) for n in range(2, 2002) for i in range(7)]
    lucky, dark = events.count("lucky"), events.count("dark")
    share = (lucky + dark) / len(events)
    assert 0.04 <= share <= 0.06
    assert lucky > dark > 0  # 3% lucky against 2% dark: the tilt is kind, never harsh
    assert m.OMENS["lucky"]["factor"] == 0.7 and m.OMENS["dark"]["factor"] == 1.3


def test_a_lucky_break_scales_that_events_severity_and_nothing_else(game_env):
    m = game_env.module
    number, index = _run_with_omen(m, "lucky")
    plain = m.RunState(run_number=number)
    marked = m.RunState(run_number=number)
    assert marked.set_omens(True) is True
    assert abs(marked.severity_at(index) - plain.severity_at(index) * 0.7) < 1e-9
    for other in range(7):
        if m.omen_for(number, other) is None:
            assert marked.severity_at(other) == plain.severity_at(other)


def test_a_dark_omen_sharpens_the_event(game_env):
    m = game_env.module
    number, index = _run_with_omen(m, "dark")
    plain, marked = m.RunState(run_number=number), m.RunState(run_number=number)
    marked.set_omens(True)
    assert abs(marked.severity_at(index) - plain.severity_at(index) * 1.3) < 1e-9
    assert marked.omen_at(index) == "dark" and plain.omen_at(index) is None


def test_the_next_event_line_names_the_omen_before_the_event_is_faced(game_env):
    m = game_env.module
    number, index = _run_with_omen(m, "dark")
    m.run = m.RunState(run_number=number)
    _tick(game_env, True)
    assert game_env.run.omens is True
    for _ in range(index):
        game_env.resolve_event()
    text = game_env.elements["next-event-display"].innerText
    assert "Dark omen (×1.3 severity)" in text
    # the damage preview already contains it (low <= expected <= high stays true)
    damage, _severity = m.expected_next_event_damage(game_env.run)
    low, high = m.expected_damage_range(game_env.run)
    assert low - 1e-6 <= damage <= high + 1e-6
    before = game_env.run.resources
    game_env.resolve_event()
    entry = game_env.run.event_log[-1]
    assert entry["omen"] == "dark"
    assert abs(entry["damage"] - damage) < 1e-6 and game_env.run.resources <= before
    assert "Dark omen" in game_env.elements["last-event-display"].innerText
    assert "Dark omen" in m.event_announcement(entry)


def test_the_schedule_strip_detail_names_the_omen(game_env):
    m = game_env.module
    number, index = _run_with_omen(m, "lucky")
    m.run = m.RunState(run_number=number)
    m.run.set_omens(True)
    entries = m.schedule_strip_entries(m.run)
    assert entries[index]["omen"] == "lucky"
    assert "Lucky break" in m.schedule_entry_text(entries[index])
    quiet = next(i for i in range(7) if m.omen_for(number, i) is None)
    assert entries[quiet]["omen"] is None and "Lucky" not in m.schedule_entry_text(entries[quiet])


def test_without_the_option_nothing_changes_even_on_an_omen_event(game_env):
    m = game_env.module
    number, index = _run_with_omen(m, "lucky")
    run = m.RunState(run_number=number)
    assert run.omens is False and run.omen_at(index) is None and run.severity_modifier(index) == 1.0
    m.run = run
    m.render()
    assert "Lucky" not in game_env.elements["next-event-display"].innerText


def test_a_challenge_run_and_a_started_run_ignore_the_option(game_env):
    m = game_env.module
    assert m.RunState(normalised=True, draw=4).set_omens(True) is False
    run = m.RunState(run_number=3)
    run.resolve_next_event()
    assert run.set_omens(True) is False and run.omens is False


def test_the_option_blurb_lists_the_exact_events_beforehand(game_env):
    m = game_env.module
    number, index = _run_with_omen(m, "lucky")
    m.run = m.RunState(run_number=number)
    m.render()
    assert game_env.elements["omens-blurb"].innerText.startswith("Off.")
    _tick(game_env, True)
    text = game_env.elements["omens-blurb"].innerText
    assert text.startswith(f"On. Run {number}:") and f"event {index + 1} is a lucky break" in text
    assert game_env.elements["run-options-status"].innerText == "Active in this run: Lucky breaks and dark omens."
    m.run = m.RunState(run_number=1)
    _tick(game_env, True)
    assert "run 1 is the fixed baseline" in game_env.elements["omens-blurb"].innerText


def test_the_run_log_remembers_omens_and_past_runs_show_them(game_env):
    m = game_env.module
    number, index = _run_with_omen(m, "dark")
    m.run = m.RunState(run_number=number)
    _tick(game_env, True)
    m.runstate.highest_awarded_run = number - 1
    for _ in range(7):
        game_env.resolve_event()
    logged = m.run_log_history[-1]
    assert logged["omens"] is True and logged["event_log"][index]["omen"] == "dark"
    holder = m.document.createElement("div")
    m._render_event_breakdown_lines(holder, logged["event_log"])
    assert any("Dark omen" in child.innerText for child in holder.children)


def test_omens_round_trip_through_a_save_and_old_saves_load_without_them(game_env):
    m = game_env.module
    assert "omens" not in m.get_state()
    number, _index = _run_with_omen(m, "lucky")
    m.run = m.RunState(run_number=number)
    _tick(game_env, True)
    game_env.resolve_event()
    saved = m.get_state()
    assert saved["omens"] is True
    m.run = m.RunState(run_number=number)
    m.load_state(saved)
    assert game_env.run.omens is True
    saved.pop("omens")
    m.load_state(saved)
    assert game_env.run.omens is False
    saved["omens"] = "yes"
    m.load_state(saved)
    assert game_env.run.omens is False  # only a real true counts


def test_the_omens_checkbox_is_built_labelled_and_wired(game_env):
    box = game_env.elements["omens-toggle"]
    assert box.getAttribute("type") == "checkbox" and box.checked is False
    assert box._listeners["change"], "game.py must wire the omens checkbox"
    assert "omens-toggle" in game_env.module.RUN_OPTION_IDS
