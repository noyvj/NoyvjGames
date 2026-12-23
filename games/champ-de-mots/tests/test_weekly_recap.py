"""L-21: the weekly recap card. Tallies per real calendar week (Monday to Sunday), frozen when the week ends, shown
as a card the player opens (the toggle only says it is ready), saved only once a week was counted."""
import calendar
import json
import sys
import types


def _day(module, text):
    module._today_override = text


def _water(game_env, plots, correct=True):
    for plot in plots:
        game_env.module.state.review(plot.plot_id, correct)


def test_a_week_changes_on_monday_not_on_sunday(game_env):
    module = game_env.module
    assert calendar.weekday(2026, 12, 14) == 0  # a Monday
    monday = module.week_index("2026-12-14")
    assert module.week_index("2026-12-20") == monday  # the Sunday of that week
    assert module.week_index("2026-12-21") == monday + 1
    assert module.week_index("nonsense") == -1


def test_the_tallies_count_waterings_misses_best_run_and_new_automated_plots(game_env):
    module = game_env.module
    plots = module.state.plots
    _day(module, "2026-12-14")
    _water(game_env, plots[:3])
    _water(game_env, [plots[5]], correct=False)
    _water(game_env, [plots[5]], correct=False)
    _water(game_env, [plots[6]], correct=False)
    module.combo_count = 4
    module.note_study_answer()
    assert module.week_stats["watered"] == 3
    assert module.week_stats["misses"] == {plots[5].plot_id: 2, plots[6].plot_id: 1}
    assert module.week_stats["best_combo"] == 4
    module.combo_count = 2
    module.note_study_answer()
    assert module.week_stats["best_combo"] == 4  # only goes up within a week
    assert module.week_stats["new_auto"] == 0
    for _ in range(6):
        module.state.review(plots[0].plot_id, True)
        module.state.advance_day(plots[0].interval_days)
    module.note_study_answer()
    assert module.week_stats["new_auto"] == 1


def test_nothing_is_counted_without_a_real_date(game_env):
    module = game_env.module
    _day(module, None)
    _water(game_env, module.state.plots[:2])
    module.note_study_answer()
    assert module.week_stats["week"] == -1 and module.week_stats["watered"] == 0
    assert "recap" not in module.get_state()


def test_a_new_week_freezes_the_old_one_and_the_toggle_says_the_recap_is_ready(game_env):
    module = game_env.module
    plots = module.state.plots
    _day(module, "2026-12-16")
    _water(game_env, plots[:2])
    _water(game_env, [plots[9]], correct=False)
    module.combo_count = 3
    module.note_study_answer()
    assert module.recap_ready() is False  # the week is not over
    assert module.recap_summary()[1] == "This week so far"
    _day(module, "2026-12-22")
    _water(game_env, plots[2:3])
    prev = module.week_stats["prev"]
    assert (prev["watered"], prev["best_combo"], prev["hardest"]) == (2, 3, plots[9].plot_id)
    assert module.week_stats["watered"] == 1  # the new week restarted
    module.render()
    assert game_env.elements["recap-toggle-button"].innerText == "🗓️ Weekly recap (ready)"
    game_env.elements["recap-toggle-button"].dispatch("click", None)
    text = " ".join(n.innerText for n in game_env.elements["recap-panel"].descendants())
    assert "Last week" in text and "Plots watered: 2" in text and "Best run of correct answers: 3" in text
    assert "Hardest word:" in text and "missed 1 time;" in text
    game_env.elements["recap-close-button"].dispatch("click", None)
    assert game_env.elements["recap-toggle-button"].innerText == "🗓️ Weekly recap"  # seen: no longer "ready"
    assert module.recap_ready() is False


def test_an_empty_recap_is_friendly_and_a_quiet_week_is_not_scolded(game_env):
    game_env.elements["recap-toggle-button"].dispatch("click", None)
    text = " ".join(n.innerText for n in game_env.elements["recap-panel"].descendants())
    assert "Nothing to show yet" in text and "A quiet week is fine" in text
    for word in ("fail", "streak", "missed days", "behind"):
        assert word not in text.lower()


def test_the_picture_goes_to_the_page_hook_with_the_cards_lines(game_env):
    module = game_env.module
    _day(module, "2026-12-14")
    _water(game_env, module.state.plots[:1])
    module.note_study_answer()
    assert module.save_picture() is False  # there is no page (so no hook) under pytest
    sent = []
    sys.modules["js"].window = types.SimpleNamespace(championRecapImage=lambda title, lines: sent.append((title, lines)))
    assert module.save_picture() is True
    title, lines = sent[0]
    assert title == "Le Champ de Mots: this week so far"
    assert json.loads(lines)[0] == "Plots watered: 1"


def test_the_recap_is_saved_only_once_counted_and_round_trips(game_env):
    module = game_env.module
    plots = module.state.plots
    assert "recap" not in module.get_state()
    _day(module, "2026-12-16")
    _water(game_env, plots[:2])
    _water(game_env, [plots[4]], correct=False)
    module.note_study_answer()
    _day(module, "2026-12-23")
    _water(game_env, plots[2:3])
    data = json.loads(json.dumps(module.get_state()))
    assert data["recap"]["prev"]["watered"] == 2
    module.load_week_stats(None)
    assert module.week_stats["week"] == -1 and module.week_stats["prev"] is None
    module.load_state(data)
    module.load_state(data)
    assert module.week_stats == data["recap"]


def test_bad_recap_values_in_a_save_fall_back(game_env):
    module = game_env.module
    plot_id = module.state.plots[0].plot_id
    module.load_week_stats({
        "week": "x", "watered": -5, "best_combo": True, "new_auto": 3.5, "last_auto": "z",
        "misses": {plot_id: 2, "nope": 9, 4: 1}, "prev": {"week": 1, "hardest": "nope", "watered": 4}, "seen": "q",
    })
    stats = module.week_stats
    assert stats["week"] == 0 and stats["watered"] == 0 and stats["best_combo"] == 0 and stats["new_auto"] == 0
    assert stats["misses"] == {plot_id: 2}
    assert stats["prev"]["hardest"] == "" and stats["prev"]["watered"] == 4
    module.load_week_stats("garbage")
    assert module.week_stats["week"] == -1
