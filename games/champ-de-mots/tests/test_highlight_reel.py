"""L-27: the highlight reel on the arcade result screens (best combo, quickest right answer, toughest word beaten)."""


def _reel(env):
    import champ_minigames_reel

    return champ_minigames_reel


def _clock(monkeypatch, reel):
    now = {"ms": 1000.0}
    monkeypatch.setattr(reel, "now_ms", lambda: now["ms"])
    return now


def test_best_combo_quickest_and_toughest(game_env, monkeypatch):
    reel = _reel(game_env)
    now = _clock(monkeypatch, reel)
    reel.start_run("blitz")
    now["ms"] += 4000
    reel.note_answer("blitz", False)
    reel.note_word("le pain", False)
    for step in (3000, 1500, 2500):
        now["ms"] += step
        reel.note_answer("blitz", True)
    reel.note_word("le pain", True)
    text = reel.reel_text("blitz")
    assert "best combo 3 in a row" in text
    assert "quickest right answer 1.5 s" in text
    assert "toughest word beaten: le pain (missed 1 time before)" in text


def test_a_new_run_starts_clean_and_a_run_with_nothing_says_nothing(game_env, monkeypatch):
    reel = _reel(game_env)
    _clock(monkeypatch, reel)
    reel.start_run("sprint")
    assert reel.reel_text("sprint") == ""
    assert reel.reel_text("cafe") == ""


def test_without_a_page_clock_there_is_no_quickest_answer(game_env):
    reel = _reel(game_env)
    reel.start_run("racer")
    reel.note_answer("racer", True)
    reel.note_answer("racer", True)
    assert reel.reel_text("racer") == "Highlights: best combo 2 in a row."


def test_the_blitz_result_screen_shows_the_reel(game_env, monkeypatch):
    reel = _reel(game_env)
    now = _clock(monkeypatch, reel)
    mg = game_env.module.minigames
    mg.start_blitz()
    for _ in range(2):
        now["ms"] += 2000
        mg.submit_blitz_choice(mg.blitz_question["answer"])
    mg.blitz_time_remaining = 1
    game_env.module.blitz_tick()
    summary = game_env.elements["blitz-summary"].innerText
    assert "Highlights: best combo 2 in a row; quickest right answer 2.0 s." in summary


def test_review_and_proficiency_stay_untimed(game_env):
    from champ_leech import session_highlights_text

    assert "quickest" not in session_highlights_text()


def _page_timer(monkeypatch, times):
    """Stands in for window.champAnswerTimer (page-hooks.js): take() hands out the given times in order."""
    import sys

    left = list(times)

    class Timer:
        def start(self, key):
            pass

        def take(self, key):
            return left.pop(0) if left else None

    class Window:
        champAnswerTimer = Timer()

    monkeypatch.setattr(sys.modules["js"], "window", Window(), raising=False)


def test_review_results_show_the_quickest_right_answer_and_the_dashboard_does_not(game_env, monkeypatch):
    from champ_leech import _with_highlights, note_answer_time, session_highlights_text

    _page_timer(monkeypatch, [900, 4200, 2600, 3100])
    note_answer_time("review", False)     # a wrong answer never counts, however fast
    for _ in range(3):
        note_answer_time("review", True)
    assert "quickest right answer 2.6 s" in _with_highlights("Score.")
    assert "quickest" not in session_highlights_text()


def test_a_real_review_session_hands_the_page_time_over(game_env, monkeypatch):
    import champ_leech
    import champ_runstate as runstate

    _page_timer(monkeypatch, [1500])
    game = game_env.module
    game.start_review("word")
    assert runstate.review_question is not None
    game.submit_review_answer(runstate.review_question["answer"])
    assert champ_leech.session_highlights["quickest_ms"] == 1500
