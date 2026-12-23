"""Z-6: Grid's side of the weekly hub-wide challenge. The modifiers are three campaign levels the game already has (Coal
town, Old guard, Net-zero grid); taking the challenge on starts the level before the first build, the card's progress line
comes from the level's own state, and the week is recorded as done only when the level says it was won."""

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


def _build_until_goal(env, rounds):
    for _ in range(rounds):
        for plant in ("wind", "solar", "hydro", "wind", "solar"):
            for _ in range(3):
                if env.state.funds >= env.state.plant_cost(plant) and not env.state.build_block_reason(plant):
                    env.build(plant)
        env.advance_round()
        if env.state.campaign_result:
            break


def test_nothing_happens_when_it_is_not_grids_week(game_env, card):
    m = game_env.module
    assert m.weekly_adapter.sync() is None
    card["week"]("drift_standard_thriving")          # another game's modifier: Grid does not implement it
    assert m.weekly_adapter.sync() is None
    assert card["reports"] == [] and game_env.state.campaign_level == ""


def test_the_card_shows_without_judging_a_run_that_was_not_taken_on(game_env, card):
    card["week"]("grid_level_coal_town", accepted=False)
    game_env.module.weekly_adapter.sync()
    assert card["reports"] == [("", False, "")]
    assert game_env.state.campaign_level == "" and card["finished"] == 0


def test_taking_it_on_starts_the_level_once_before_the_first_build(game_env, card):
    m = game_env.module
    card["week"]("grid_level_coal_town")
    m.render()
    assert game_env.state.campaign_level == "coal_town" and game_env.state.plant_counts["coal"] == 5
    text, done, note = card["reports"][-1]
    assert done is False and "Coal town" in text and "level was started for you" in note and "unranked" in note
    assert m.weekly_adapter.just_applied is False        # the redraw after setting up does not set up again


def test_a_run_already_under_way_is_left_alone_and_says_so(game_env, card):
    m = game_env.module
    game_env.build("wind")
    card["week"]("grid_level_old_guard")
    m.render()
    assert game_env.state.campaign_level == ""
    text, done, note = card["reports"][-1]
    assert "already under way" in note and "Old guard" in note and done is False


def test_the_progress_line_reads_the_levels_own_state_and_never_says_missed(game_env, card):
    m = game_env.module
    card["week"]("grid_level_coal_town")
    m.render()
    game_env.advance_round()
    assert card["reports"][-1][0].startswith("Coal town: round 1 of 8 played.")
    game_env.state.campaign_result = "ended"
    m.render()
    text, done, note = card["reports"][-1]
    assert done is False and "ended after 8 rounds" in text and "Nothing is lost" in note
    assert "missed" not in (text + note).lower()


def test_winning_the_level_records_the_week_once(game_env, card):
    m = game_env.module
    card["week"]("grid_level_coal_town")
    m.render()
    _build_until_goal(game_env, 8)
    assert game_env.state.campaign_result == "won"
    m.render()
    assert card["reports"][-1][1] is True and card["finished"] >= 1


def test_winning_a_different_level_does_not_count(game_env, card):
    m = game_env.module
    card["week"]("grid_level_net_zero_grid")
    game_env.build("wind")                               # started: the level is not set up for us
    game_env.state.campaign_level, game_env.state.campaign_result = "first_light", "won"
    m.render()
    assert card["reports"][-1][1] is False and card["finished"] == 0
    assert "Open the Net-zero grid level" in card["reports"][-1][0]


def test_a_week_already_done_shows_done_and_checks_nothing(game_env, card):
    card["week"]("grid_level_old_guard", done=True)
    game_env.module.render()
    assert card["reports"][-1] == ("", True, "") and game_env.state.campaign_level == ""


def test_every_modifier_is_a_real_campaign_level(game_env):
    m = game_env.module
    assert set(m.WEEKLY_LEVELS) == set(m.weekly_adapter.checks) == set(m.weekly_adapter.applies)
    assert all(level in m.CAMPAIGN_LEVELS for level in m.WEEKLY_LEVELS.values())


def test_the_save_does_not_change(game_env, card):
    card["week"]("grid_level_coal_town")
    game_env.module.render()
    state = game_env.module.get_state()
    assert "weekly" not in str(state).lower()
