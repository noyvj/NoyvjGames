"""Z-6: Aftermath's side of the weekly hub-wide challenge. The modifiers are two of its own opt-in run options (the Deluge and
Famine curses, the Fortified Slum twist) with a result to finish with; taking the challenge on sets the option while the run has
not started, the progress line reads the run's own state, and the week is recorded as done only when a plain classic run with
that option ends with enough resources left."""

import pytest
import weekly as weekly_lib


@pytest.fixture
def card(monkeypatch):
    """Stands in for shared/weekly.js: the week's status plus a log of what the game reports to the card."""
    box = {"status": None, "reports": [], "finished": 0}
    monkeypatch.setattr(weekly_lib, "status", lambda game: box["status"])
    monkeypatch.setattr(weekly_lib, "report", lambda game, text, done=False, note="": box["reports"].append((text, done, note)) or True)

    def finish(game):
        box["finished"] += 1
        return True

    monkeypatch.setattr(weekly_lib, "finish", finish)

    def week(modifier, accepted=True, done=False):
        box["status"] = {"week": "2026-W52", "modifier": modifier, "title": "t", "accepted": accepted, "done": done}

    box["week"] = week
    return box


def _run():
    import aftermath_runstate
    return aftermath_runstate.run


def _play(run, plan):
    """Spends the starting resources as `plan` says, then faces every event."""
    while not run.is_complete():
        kind = plan(run)
        while (kind == "res" and run.invest_resilience()) or (kind == "grow" and run.invest_growth()):
            pass
        run.resolve_next_event()


def test_nothing_happens_when_it_is_not_aftermaths_week(game_env, card):
    m = game_env.module
    assert m.weekly_adapter.sync() is None
    card["week"]("grid_level_coal_town")
    assert m.weekly_adapter.sync() is None
    assert card["reports"] == [] and _run().curses == () and _run().twist == "none"


def test_the_card_shows_without_judging_a_run_not_taken_on(game_env, card):
    card["week"]("aftermath_deluge_famine", accepted=False)
    game_env.module.weekly_adapter.sync()
    assert card["reports"] == [("", False, "")]
    assert _run().curses == () and card["finished"] == 0


def test_taking_the_curses_on_sets_them_once_before_the_first_event(game_env, card):
    m = game_env.module
    card["week"]("aftermath_deluge_famine")
    m.render()
    assert _run().curses == ("deluge", "famine")
    text, done, note = card["reports"][-1]
    assert done is False and text.startswith("Run 1: event 0 of 7 faced") and "curses were set for you" in note
    assert m.weekly_adapter.just_applied is False


def test_a_run_already_under_way_is_left_alone_and_says_so(game_env, card):
    m = game_env.module
    _run().invest_growth()
    _run().resolve_next_event()
    card["week"]("aftermath_fortified_slum")
    m.render()
    assert _run().twist == "none"
    text, done, note = card["reports"][-1]
    assert "already started" in note and "needs the Fortified Slum twist" in text and done is False


def test_the_twist_is_set_for_you_and_the_card_tracks_the_run(game_env, card):
    m = game_env.module
    card["week"]("aftermath_fortified_slum")
    m.render()
    assert _run().twist == "fortified_slum" and "twist was set for you" in card["reports"][-1][2]


def test_finishing_the_twist_run_with_enough_records_the_week(game_env, card):
    m = game_env.module
    card["week"]("aftermath_fortified_slum")
    m.render()
    _play(_run(), lambda run: "grow" if run.event_index < 3 else "res")
    assert _run().is_complete()
    _run().resources = 130.0                       # the run's own resources are the score; set a known value
    m.render()
    text, done, note = card["reports"][-1]
    assert done is True and "at least 120" in text and card["finished"] >= 1


def test_finishing_below_the_target_is_kind_and_never_missed(game_env, card):
    m = game_env.module
    card["week"]("aftermath_deluge_famine")
    m.render()
    _play(_run(), lambda run: "res")
    m.render()
    text, done, note = card["reports"][-1]
    assert done is False and card["finished"] == 0 and "25 was the target" in text and "Nothing is lost" in note
    assert "missed" not in (text + note).lower()


def test_the_curses_run_is_done_with_25_or_more_left(game_env, card):
    m = game_env.module
    card["week"]("aftermath_deluge_famine")
    m.render()
    _play(_run(), lambda run: "res")
    _run().resources = 25.0
    m.render()
    assert card["reports"][-1][1] is True and card["finished"] >= 1


def test_only_a_plain_classic_run_counts(game_env, card):
    m = game_env.module
    card["week"]("aftermath_deluge_famine")
    m.render()
    _run().extended = True
    m.render()
    assert card["reports"][-1][1] is False and "plain classic run" in card["reports"][-1][0]


def test_a_week_already_done_shows_done_and_checks_nothing(game_env, card):
    card["week"]("aftermath_fortified_slum", done=True)
    game_env.module.render()
    assert card["reports"][-1] == ("", True, "") and _run().twist == "none"


def test_every_modifier_is_checked_and_applied_and_the_save_is_unchanged(game_env, card):
    m = game_env.module
    assert set(m.WEEKLY_MODIFIERS) == set(m.weekly_adapter.checks) == set(m.weekly_adapter.applies)
    card["week"]("aftermath_deluge_famine")
    m.render()
    assert "weekly" not in str(m.get_state()).lower()
