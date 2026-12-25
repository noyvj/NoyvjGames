"""FY-D6: Herd's side of the weekly hub-wide challenge. The modifier is the challenge ladder's "Profit under a 15 methane cap" at
bronze or better, read from the farm being played with the ladder's own rule."""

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
    assert card["reports"] == [] and m.farm.round_number == 1


def test_the_card_shows_without_setting_up_or_judging_a_run_not_taken_on(game_env, card):
    m = game_env.module
    card["week"]("herd_cap_profit", accepted=False)
    m.render()
    assert card["reports"][-1] == ("", False, "")
    assert card["finished"] == 0 and m.farm.round_number == 1


def test_a_week_already_done_shows_done_and_sets_nothing_up(game_env, card):
    m = game_env.module
    card["week"]("herd_cap_profit", done=True)
    m.render()
    assert card["reports"][-1] == ("", True, "") and m.farm.round_number == 1


def test_the_week_never_reaches_the_save(game_env, card):
    m = game_env.module
    card["week"]("herd_cap_profit")
    m.render()
    assert "weekly" not in str(m.get_state()).lower()


def test_taking_it_on_reads_the_farm_as_it_stands(game_env, card):
    m = game_env.module
    card["week"]("herd_cap_profit")
    m.render()
    text, done, note = card["reports"][-1]
    assert done is False and "Round 1 of 20" in text and "Bronze needs 350 funds" in text and note == ""


def test_twenty_rounds_under_the_cap_with_a_small_herd_finishes_the_week(game_env, card):
    m = game_env.module
    card["week"]("herd_cap_profit")
    m.render()
    for _ in range(5):
        game_env.grow_herd()
    for _ in range(20):
        game_env.advance_round()
    text, done, _ = card["reports"][-1]
    assert done is True and ("bronze" in text or "silver" in text)
    assert card["finished"] >= 1


def test_doing_nothing_does_not_finish_it_and_says_so_kindly(game_env, card):
    m = game_env.module
    card["week"]("herd_cap_profit")
    for _ in range(20):
        game_env.advance_round()
    text, done, note = card["reports"][-1]
    assert done is False and card["finished"] == 0 and "300 funds" in text and "Nothing is wasted" in note


def test_a_farm_on_custom_rules_is_not_judged(game_env, card):
    m = game_env.module
    card["week"]("herd_cap_profit")
    m.farm.custom_rules_used = True
    m.render()
    text, done, _ = card["reports"][-1]
    assert done is False and "standard rules" in text and card["finished"] == 0


def test_the_sandbox_completes_nothing(game_env, card):
    m = game_env.module
    card["week"]("herd_cap_profit")
    m.runstate.sandbox_active = True
    card["reports"].clear()
    m.sync_weekly(m.render)
    assert card["reports"] == [] and card["finished"] == 0
