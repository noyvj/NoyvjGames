"""FY-D6: Continuum's side of the weekly hub-wide challenge. The modifier is the Tribal era sprint with any medal: taking the
challenge on starts the sprint (only when the city has not started) and the week is recorded as done when the sprint ends with a
medal."""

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
    assert card["reports"] == [] and m.sprint_era is None


def test_the_card_shows_without_setting_up_or_judging_a_run_not_taken_on(game_env, card):
    m = game_env.module
    card["week"]("continuum_tribal_sprint", accepted=False)
    m.render()
    assert card["reports"][-1] == ("", False, "")
    assert card["finished"] == 0 and m.sprint_era is None


def test_a_week_already_done_shows_done_and_sets_nothing_up(game_env, card):
    m = game_env.module
    card["week"]("continuum_tribal_sprint", done=True)
    m.render()
    assert card["reports"][-1] == ("", True, "") and m.sprint_era is None


def test_the_week_never_reaches_the_save(game_env, card):
    m = game_env.module
    card["week"]("continuum_tribal_sprint")
    m.render()
    assert "weekly" not in str(m.get_state()).lower()


def _play_sprint(game_env, roles):
    state = game_env.module.state
    for _ in range(20):
        k = 0
        while roles and state.idle_workers() > 0 and k < 200:
            state.assign_worker(roles[k % len(roles)])
            k += 1
        game_env.advance_season()


def test_taking_it_on_starts_the_sprint_and_keeps_the_city(game_env, card):
    m = game_env.module
    mine = m.state
    card["week"]("continuum_tribal_sprint")
    m.render()
    assert m.sprint_era == "tribal" and m.state is not mine
    text, done, note = card["reports"][-1]
    assert done is False and text.startswith("Tribal sprint: season 0 of 20") and "started for you" in note


def test_a_city_under_way_is_left_alone(game_env, card):
    m = game_env.module
    game_env.advance_season()
    card["week"]("continuum_tribal_sprint")
    m.render()
    text, done, note = card["reports"][-1]
    assert m.sprint_era is None and done is False and "Open Era sprints" in text and "left alone" in note


def test_a_medal_in_the_sprint_finishes_the_week(game_env, card):
    m = game_env.module
    card["week"]("continuum_tribal_sprint")
    m.render()
    _play_sprint(game_env, ["foragers", "foragers", "foragers", "gatherers", "crafters", "keepers"])
    text, done, _ = card["reports"][-1]
    assert m.sprint_run["medal"] is not None and done is True and "medal" in text and card["finished"] >= 1


def test_a_sprint_with_no_medal_is_stated_kindly(game_env, card):
    m = game_env.module
    card["week"]("continuum_tribal_sprint")
    m.render()
    _play_sprint(game_env, [])
    text, done, note = card["reports"][-1]
    assert done is False and card["finished"] == 0 and "no medal" in text and "Nothing is wasted" in note


def test_the_watched_copy_completes_nothing(game_env, card):
    m = game_env.module
    card["week"]("continuum_tribal_sprint")
    m.runstate.watch_active = True
    card["reports"].clear()
    m.sync_weekly(m.render)
    assert card["reports"] == [] and m.sprint_era is None
