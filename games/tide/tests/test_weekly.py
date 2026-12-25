"""FY-D6: Tide's side of the weekly hub-wide challenge. The modifier is the First Tide Harbor Trial at par: taking the challenge on
starts the trial (only when the run has not started) and the week is recorded as done when the booked score reaches par."""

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
        box["status"] = {"week": "2027-W11", "modifier": modifier, "title": "t", "accepted": accepted, "done": done}

    box["week"] = week
    return box


def test_nothing_happens_when_it_is_not_this_games_week(game_env, card):
    m = game_env.module
    assert m.weekly_adapter.sync() is None
    card["week"]("grid_level_coal_town")
    m.render()
    assert card["reports"] == [] and m.state.trial is None


def test_the_card_shows_without_setting_up_or_judging_a_run_not_taken_on(game_env, card):
    m = game_env.module
    card["week"]("tide_first_tide_par", accepted=False)
    m.render()
    assert card["reports"][-1] == ("", False, "")
    assert card["finished"] == 0 and m.state.trial is None


def test_a_week_already_done_shows_done_and_sets_nothing_up(game_env, card):
    m = game_env.module
    card["week"]("tide_first_tide_par", done=True)
    m.render()
    assert card["reports"][-1] == ("", True, "") and m.state.trial is None


def test_the_week_never_reaches_the_save(game_env, card):
    m = game_env.module
    card["week"]("tide_first_tide_par")
    m.render()
    assert "weekly" not in str(m.get_state()).lower()


def _play_trial(game_env, category):
    m = game_env.module
    while m.state.trial and not m.state.trial["done"]:
        while m.state.invest(category):
            pass
        m.state.advance_season()
    m.render()


def test_taking_it_on_starts_the_trial_on_an_untouched_run(game_env, card):
    m = game_env.module
    card["week"]("tide_first_tide_par")
    m.render()
    assert m.state.trial["id"] == "first_tide"
    text, done, note = card["reports"][-1]
    assert done is False and "12 seasons to play" in text and "par is 119" in text and "started for you" in note


def test_a_run_under_way_is_left_alone(game_env, card):
    m = game_env.module
    game_env.advance_season()
    mine = m.state
    card["week"]("tide_first_tide_par")
    m.render()
    text, done, note = card["reports"][-1]
    assert m.state is mine and m.state.trial is None
    assert done is False and "Open Harbor Trials" in text and "left alone" in note


def test_reaching_par_finishes_the_week(game_env, card):
    m = game_env.module
    card["week"]("tide_first_tide_par")
    m.render()
    _play_trial(game_env, "adaptation")
    text, done, _ = card["reports"][-1]
    assert m.state.trial["score"] >= 119 and done is True and "par was 119" in text and card["finished"] >= 1


def test_a_score_below_par_is_stated_kindly(game_env, card):
    m = game_env.module
    card["week"]("tide_first_tide_par")
    m.render()
    _play_trial(game_env, "output")
    text, done, note = card["reports"][-1]
    assert done is False and card["finished"] == 0 and "par is 119" in text and "Nothing is wasted" in note


def test_the_watched_copy_completes_nothing(game_env, card):
    m = game_env.module
    card["week"]("tide_first_tide_par")
    m.runstate.watch_active = True
    card["reports"].clear()
    m.sync_weekly(m.render)
    assert card["reports"] == [] and m.state.trial is None
