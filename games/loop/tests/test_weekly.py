"""FY-D6: Loop's side of the weekly hub-wide challenge. The modifier is Loop's own Factory floor puzzle: taking the challenge on opens
the level (only while the player's chain has not started), the progress line reads the level's own state and the week is recorded
as done only when the level says it is solved."""

import itertools

import pytest
import weekly as weekly_lib

from .test_bottleneck import cycles_for, plans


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
    assert card["reports"] == [] and m.chain.puzzle is None


def test_the_card_shows_without_setting_up_or_judging_a_run_not_taken_on(game_env, card):
    m = game_env.module
    card["week"]("loop_factory_floor", accepted=False)
    m.render()
    assert card["reports"][-1] == ("", False, "")
    assert card["finished"] == 0 and m.chain.puzzle is None


def test_a_week_already_done_shows_done_and_sets_nothing_up(game_env, card):
    m = game_env.module
    card["week"]("loop_factory_floor", done=True)
    m.render()
    assert card["reports"][-1] == ("", True, "") and m.chain.puzzle is None


def test_the_week_never_reaches_the_save(game_env, card):
    m = game_env.module
    card["week"]("loop_factory_floor")
    m.render()
    assert "weekly" not in str(m.get_state()).lower()


def test_taking_it_on_opens_the_level_and_keeps_the_players_chain(game_env, card):
    m = game_env.module
    mine = m.chain
    card["week"]("loop_factory_floor")
    m.render()
    assert m.chain.puzzle["id"] == "factory_floor" and m.parked_chain is mine
    text, done, note = card["reports"][-1]
    assert done is False and text.startswith("Factory floor: 0 of 20 cycles used") and "opened for you" in note
    assert m.weekly_adapter.just_applied is False


def test_a_chain_under_way_is_left_alone(game_env, card):
    m = game_env.module
    game_env.advance_cycle()
    mine = m.chain
    card["week"]("loop_factory_floor")
    m.render()
    text, done, note = card["reports"][-1]
    assert m.chain is mine and m.chain.puzzle is None
    assert done is False and "Open the Factory floor level" in text and "left alone" in note


def test_solving_the_level_finishes_the_week(game_env, card):
    m = game_env.module
    card["week"]("loop_factory_floor")
    m.render()
    assert any(
        cycles_for(game_env, widths, order) is not None
        for widths in list(plans(game_env)) for order in itertools.permutations(("repair", "reuse", "recycle"))
    )
    m.render()
    text, done, _ = card["reports"][-1]
    assert m.chain.puzzle_outcome() == "won"
    assert done is True and "solved in" in text and card["finished"] >= 1


def test_using_every_cycle_is_stated_kindly(game_env, card):
    m = game_env.module
    card["week"]("loop_factory_floor")
    m.render()
    for _ in range(20):
        game_env.advance_cycle()
    m.render()
    text, done, note = card["reports"][-1]
    assert done is False and card["finished"] == 0 and "all 20 cycles are used" in text and "Nothing is wasted" in note


def test_the_watched_copy_completes_nothing(game_env, card):
    m = game_env.module
    m.watch_start()
    card["week"]("loop_factory_floor")
    card["reports"].clear()
    m.render()
    assert card["reports"] == [] and card["finished"] == 0
