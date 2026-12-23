"""L-22: the optional study timer. A plain, user-started timer: crops grow in discrete steps, a finished session adds a
point to the practice score, stopping early loses nothing. The clock is the minigame side's (champ_minigames_clock)."""


def _open(game_env):
    game_env.elements["focus-toggle-button"].dispatch("click", None)


def _button(game_env, button_id):
    panel = game_env.elements["focus-panel"]
    for node in panel.descendants():
        if node.id == button_id:
            return node
    raise AssertionError(f"no {button_id} in the focus panel")


def test_crop_stage_only_goes_up_and_stays_in_range(game_env):
    module = game_env.module
    stages = [module.crop_stage(s, 100) for s in range(0, 101, 5)]
    assert stages == sorted(stages)
    assert stages[0] == 0 and stages[-1] == 3
    assert module.crop_stage(5, 0) == 0


def test_the_panel_starts_closed_and_opens_with_three_lengths(game_env):
    assert game_env.elements["focus-panel"].hidden is True
    _open(game_env)
    assert game_env.elements["focus-panel"].hidden is False
    for minutes in (15, 25, 45):
        assert _button(game_env, f"focus-length-{minutes}-button").innerText == f"{minutes} min"
    assert _button(game_env, "focus-start-button").innerText == "Start 25 minutes"
    assert game_env.elements["focus-toggle-button"].innerText.startswith("Close")


def test_nothing_starts_by_itself_and_the_ledger_has_a_focus_mode(game_env):
    module = game_env.module
    assert "focus" in module.PRACTICE_MODES
    assert set(module.practice_ledger) == set(module.PRACTICE_MODES)
    _open(game_env)
    assert module.minigames.clock_active("focus") is False


def test_a_full_session_adds_one_point_and_says_so(game_env):
    module = game_env.module
    before = module.practice_score()
    _open(game_env)
    _button(game_env, "focus-start-button").dispatch("click", None)
    assert module.minigames.clock_active("focus") is True
    assert game_env.elements["focus-time-line"].innerText == "Time left: 25:00"
    for _ in range(25 * 60):
        module.clock_tick()
    assert module.minigames.clock_active("focus") is False
    assert module.practice_score() == before + 1
    assert module.practice_ledger["focus"]["correct"] == 1
    assert "One point added" in game_env.elements["focus-message"].innerText
    assert "finished: 1" in " ".join(n.innerText for n in game_env.elements["focus-panel"].descendants())


def test_the_crops_grow_in_steps_while_it_runs(game_env):
    module = game_env.module
    _open(game_env)
    _button(game_env, "focus-start-button").dispatch("click", None)
    seen = []
    for _ in range(25 * 60 - 1):
        module.clock_tick()
        word = game_env.elements["focus-crops-word"].innerText
        if not seen or seen[-1] != word:
            seen.append(word)
    assert seen == ["Your crops: seedlings.", "Your crops: young plants.", "Your crops: tall plants.", "Your crops: ripe crops."]
    assert game_env.elements["focus-time-line"].innerText == "Time left: 0:01"


def test_stopping_early_loses_nothing_and_costs_nothing(game_env):
    module = game_env.module
    before = module.practice_score()
    ledger_before = dict(module.practice_ledger["focus"])
    _open(game_env)
    _button(game_env, "focus-start-button").dispatch("click", None)
    for _ in range(130):
        module.clock_tick()
    _button(game_env, "focus-stop-button").dispatch("click", None)
    assert module.minigames.clock_active("focus") is False
    assert module.practice_score() == before
    assert module.practice_ledger["focus"] == ledger_before
    message = game_env.elements["focus-message"].innerText
    assert "Stopped after 2 minutes" in message and "Nothing is lost" in message


def test_the_page_timer_knows_a_study_clock_is_running(game_env):
    module = game_env.module
    assert module.minigame_run_active() is False
    module.minigames.clock_start("focus", 60)
    assert module.minigame_run_active() is True
    module.minigames.clock_stop("focus")
    assert module.minigame_run_active() is False


def test_wording_has_no_failure_or_pressure_language(game_env):
    _open(game_env)
    text = " ".join(n.innerText for n in game_env.elements["focus-panel"].descendants()).lower()
    for word in ("fail", "streak", "lose ", "penalt", "hurry"):
        assert word not in text
