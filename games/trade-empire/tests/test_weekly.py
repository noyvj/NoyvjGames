"""FY-D6: Trade Empire's side of the weekly hub-wide challenge. The modifier is the Chain Builder puzzle Ore to Alloy locked in at
silver or gold: taking the challenge on opens the puzzle (only before anything was sold) and only a lock-in counts."""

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
    assert card["reports"] == [] and m.chain_active is None


def test_the_card_shows_without_setting_up_or_judging_a_run_not_taken_on(game_env, card):
    m = game_env.module
    card["week"]("trade_empire_ore_to_alloy", accepted=False)
    m.render()
    assert card["reports"][-1] == ("", False, "")
    assert card["finished"] == 0 and m.chain_active is None


def test_a_week_already_done_shows_done_and_sets_nothing_up(game_env, card):
    m = game_env.module
    card["week"]("trade_empire_ore_to_alloy", done=True)
    m.render()
    assert card["reports"][-1] == ("", True, "") and m.chain_active is None


def test_the_week_never_reaches_the_save(game_env, card):
    m = game_env.module
    card["week"]("trade_empire_ore_to_alloy")
    m.render()
    assert "weekly" not in str(m.get_state()).lower()


def test_taking_it_on_opens_the_puzzle_on_a_new_corporation(game_env, card):
    m = game_env.module
    card["week"]("trade_empire_ore_to_alloy")
    m.render()
    assert m.chain_active == "ore_to_alloy"
    text, done, note = card["reports"][-1]
    assert done is False and "lock it in" in text and "opened for you" in note


def test_a_corporation_under_way_is_left_alone(game_env, card):
    m = game_env.module
    m.runstate.total_sales_count = 3
    card["week"]("trade_empire_ore_to_alloy")
    m.render()
    text, done, note = card["reports"][-1]
    assert m.chain_active is None and done is False and "Open the Chain Builder" in text and "left alone" in note


def test_locking_in_the_par_chain_finishes_the_week(game_env, card):
    m = game_env.module
    card["week"]("trade_empire_ore_to_alloy")
    m.render()
    assert m.chain_place_best() and m.chain_lock_in()
    m.render()
    text, done, _ = card["reports"][-1]
    assert done is True and "gold" in text and card["finished"] >= 1


def test_an_older_medal_does_not_count_on_its_own(game_env, card):
    m = game_env.module
    m.chain_enter("ore_to_alloy")
    assert m.chain_place_best() and m.chain_lock_in()
    m.chain_leave()
    m.chain_enter("ore_to_alloy")
    card["week"]("trade_empire_ore_to_alloy")
    m.render()
    text, done, _ = card["reports"][-1]
    assert done is False and card["finished"] == 0 and "lock it in" in text


def test_the_watched_copy_completes_nothing(game_env, card):
    m = game_env.module
    card["week"]("trade_empire_ore_to_alloy")
    m.runstate.watch_active = True
    card["reports"].clear()
    m.sync_weekly(m.render)
    assert card["reports"] == [] and m.chain_active is None
