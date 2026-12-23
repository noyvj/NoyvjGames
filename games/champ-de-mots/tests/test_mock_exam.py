"""L-8: the timed mock-exam simulator. A range of weeks, a countdown (the minigame-side clock), a predicted grade, a
per-topic breakdown and three things to fix; each answer is a practice-score entry and no plot's schedule moves."""
import random


def _open(game_env):
    game_env.elements["mockexam-toggle-button"].dispatch("click", None)


def _by_id(game_env):
    return {n.id: n for n in game_env.elements["mockexam-panel"].descendants() if n.id}


def _start(game_env, lo, hi):
    if "mockexam" not in game_env.module.OPEN:
        _open(game_env)
    _by_id(game_env)[f"mockexam-start-{lo}-{hi}-button"].dispatch("click", None)


def _answer_all(game_env, correct_count):
    module = game_env.module
    for index in range(len(module.exam["questions"])):
        question = module.exam["questions"][index]["question"]
        if index < correct_count:
            given = question["answer"]
        else:
            given = "zzzz" if question["mode"] == "typed" else next(c for c in question["choices"] if c != question["answer"])
        module.answer_exam(given)


def test_grade_bands_are_an_estimate_in_plain_letters(game_env):
    module = game_env.module
    assert [module.predicted_grade(p) for p in (100, 85, 84, 70, 55, 54, 0)] == ["A", "A", "B", "B", "C", "keep going", "keep going"]


def test_an_exam_draws_questions_only_from_the_chosen_weeks(game_env):
    module = game_env.module
    entries = module.build_mock_exam(3, 4, random.Random(7))
    assert len(entries) == module.EXAM_QUESTIONS
    assert {e["sequence"] for e in entries} <= {3, 4}
    assert all(e["question"]["plot_id"] for e in entries)
    again = module.build_mock_exam(3, 4, random.Random(7))
    assert [e["question"]["prompt"] for e in again] == [e["question"]["prompt"] for e in entries]
    assert module.build_mock_exam(9, 4, random.Random(1)) != []  # a reversed range is read as lo to hi


def test_starting_runs_a_countdown_of_forty_five_seconds_a_question(game_env):
    module = game_env.module
    _start(game_env, 1, 11)
    assert module.exam["phase"] == "running"
    assert module.minigames.clock_active("mockexam") is True
    assert module.minigames.clock_remaining("mockexam") == module.EXAM_QUESTIONS * module.SECONDS_PER_QUESTION
    assert _by_id(game_env)["mockexam-time-line"].innerText == "Time left: 15:00"
    module.clock_tick()
    assert _by_id(game_env)["mockexam-time-line"].innerText == "Time left: 14:59"


def test_answering_all_questions_gives_a_grade_a_breakdown_and_three_fixes(game_env):
    module = game_env.module
    before = module.practice_score()
    _start(game_env, 1, 11)
    _answer_all(game_env, correct_count=14)
    assert module.exam["phase"] == "done" and module.minigames.clock_active("mockexam") is False
    result = module.exam["result"]
    assert (result["correct"], result["total"], result["percent"], result["grade"]) == (14, 20, 70, "B")
    assert sum(t["total"] for t in result["topics"]) == 20 and sum(t["correct"] for t in result["topics"]) == 14
    assert 1 <= len(result["fix"]) <= module.FIX_COUNT
    ratios = [t["correct"] / t["total"] for t in result["fix"]]
    assert ratios == sorted(ratios) and all(r < 1 for r in ratios)
    assert module.practice_ledger["mockexam"]["total"] == 20 and module.practice_ledger["mockexam"]["correct"] == 14
    assert module.practice_score() == before + 10  # one point per correct answer, capped at the daily limit
    module.render()
    text = " ".join(n.innerText for n in game_env.elements["mockexam-panel"].descendants())
    assert "Score: 14 of 20 (70%)." in text and "Estimated grade: B (a guide from this one mock, not a promise)." in text
    assert "Fix these three things" in text and "By topic" in text


def test_a_perfect_mock_has_nothing_to_fix_and_a_weak_one_is_not_scolded(game_env):
    module = game_env.module
    _start(game_env, 1, 11)
    _answer_all(game_env, 20)
    assert module.exam["result"]["fix"] == [] and module.exam["result"]["grade"] == "A"
    module.render()
    assert "Nothing to fix" in " ".join(n.innerText for n in game_env.elements["mockexam-panel"].descendants())
    module.close_exam()
    module.render()
    _start(game_env, 1, 11)
    _answer_all(game_env, 0)
    module.render()
    text = " ".join(n.innerText for n in game_env.elements["mockexam-panel"].descendants()).lower()
    assert "keep going" in text
    for word in ("fail", "streak", "bad", "stupid"):
        assert word not in text


def test_time_running_out_ends_the_exam_and_unreached_questions_count_as_not_answered(game_env):
    module = game_env.module
    _start(game_env, 12, 23)
    module.answer_exam(module.exam["questions"][0]["question"]["answer"] if module.exam["questions"][0]["question"]["mode"] == "choice" else "x")
    for _ in range(module.EXAM_QUESTIONS * module.SECONDS_PER_QUESTION):
        module.clock_tick()
    assert module.exam["phase"] == "done"
    result = module.exam["result"]
    assert result["answered"] == 1 and result["total"] == 20
    assert "Time is up" in module.exam["feedback"]
    module.render()
    assert "were not reached" in " ".join(n.innerText for n in game_env.elements["mockexam-panel"].descendants())


def test_finishing_early_and_closing_lose_nothing_and_move_no_plot(game_env):
    module = game_env.module
    plots_before = [(p.stage, p.interval_days, p.next_due, p.ease_factor) for p in module.state.plots]
    _start(game_env, 1, 11)
    _answer_all_partial = module.answer_exam
    first = module.exam["questions"][0]["question"]
    _answer_all_partial(first["answer"] if first["mode"] == "choice" else "x")
    _by_id(game_env)["mockexam-finish-button"].dispatch("click", None)
    assert module.exam["phase"] == "done" and module.exam["result"]["answered"] == 1
    game_env.elements["mockexam-close-button"].dispatch("click", None)
    assert module.exam["phase"] == "setup" and module.minigames.clock_active("mockexam") is False
    assert game_env.elements["mockexam-panel"].hidden is True
    assert [(p.stage, p.interval_days, p.next_due, p.ease_factor) for p in module.state.plots] == plots_before


def test_closing_mid_exam_stops_the_clock(game_env):
    module = game_env.module
    _start(game_env, 1, 11)
    game_env.elements["mockexam-close-button"].dispatch("click", None)
    assert module.minigames.clock_active("mockexam") is False and module.exam["phase"] == "setup"


def test_the_page_timer_sees_a_running_exam(game_env):
    module = game_env.module
    _start(game_env, 1, 11)
    assert module.minigame_run_active() is True


def test_the_custom_range_uses_the_two_selects(game_env):
    module = game_env.module
    _open(game_env)
    ids = _by_id(game_env)
    assert len(ids["mockexam-lo-select"].children) == 23
    ids["mockexam-lo-select"].value = "5"
    ids["mockexam-hi-select"].value = "6"
    ids["mockexam-start-custom-button"].dispatch("click", None)
    assert (module.exam["lo"], module.exam["hi"]) == (5, 6)
    assert {e["sequence"] for e in module.exam["questions"]} <= {5, 6}
