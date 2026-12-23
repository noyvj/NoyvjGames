"""Z-6: Thaw's side of the weekly hub-wide challenge. The modifiers are two of Thaw's own difficulty presets with a goal read from
Region A (no critical round on Severe, degrees saved on Standard); taking the challenge on picks the preset where Thaw allows it
(before round 1), the progress line reads the region's own numbers, and the week is recorded as done only when the goal was met."""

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


def _play(env, rounds):
    """Spends everything on preserve and monitor every round, the way a careful player starts."""
    for _ in range(rounds):
        for _ in range(4):
            for category in ("preserve", "monitor", "preserve"):
                env.region.invest(category)
        env.advance_round()


def test_nothing_happens_when_it_is_not_thaws_week(game_env, card):
    m = game_env.module
    assert m.weekly_adapter.sync() is None
    card["week"]("grid_level_coal_town")
    assert m.weekly_adapter.sync() is None
    assert card["reports"] == [] and m.runstate.difficulty == "standard"


def test_the_card_shows_without_judging_a_run_not_taken_on(game_env, card):
    card["week"]("thaw_severe_calm", accepted=False)
    game_env.module.weekly_adapter.sync()
    assert card["reports"] == [("", False, "")]
    assert game_env.module.runstate.difficulty == "standard" and card["finished"] == 0


def test_taking_severe_on_picks_the_preset_once_before_round_one(game_env, card):
    m = game_env.module
    card["week"]("thaw_severe_calm")
    m.render()
    assert m.runstate.difficulty == "severe"
    text, done, note = card["reports"][-1]
    assert done is False and text.startswith("Severe: round 1 of 24") and "Severe preset was chosen for you" in note
    assert m.weekly_adapter.just_applied is False


def test_after_round_one_the_preset_cannot_be_chosen_and_says_so(game_env, card):
    m = game_env.module
    game_env.advance_round()
    card["week"]("thaw_severe_calm")
    m.render()
    assert m.runstate.difficulty == "standard"
    assert "only be chosen before round 1" in card["reports"][-1][2]
    assert "needs the Severe preset" in card["reports"][-1][0]


def test_severe_is_done_at_round_24_with_no_critical_round(game_env, card):
    m = game_env.module
    card["week"]("thaw_severe_calm")
    m.render()
    _play(game_env, 23)
    assert game_env.region.round_number == 24 and max(game_env.region.acceleration_history) < 2.0
    m.render()
    text, done, _ = card["reports"][-1]
    assert done is True and "no critical round" in text and card["finished"] >= 1


def test_a_critical_round_stops_the_severe_goal_kindly(game_env, card):
    m = game_env.module
    card["week"]("thaw_severe_calm")
    m.render()
    for _ in range(14):                                  # no investment at all: the loop runs away
        game_env.advance_round()
    m.render()
    text, done, note = card["reports"][-1]
    assert done is False and card["finished"] == 0 and "read critical" in text and "Nothing is lost" in note
    assert "missed" not in (text + note).lower()


def test_standard_is_done_when_twenty_degrees_are_saved_in_time(game_env, card):
    m = game_env.module
    card["week"]("thaw_standard_saved")
    m.render()
    _play(game_env, 23)
    assert game_env.region.round_number <= 24
    m.render()
    text, done, _ = card["reports"][-1]
    assert done is True and "degrees saved" in text and card["finished"] >= 1


def test_standard_past_the_round_limit_is_stated_kindly(game_env, card):
    m = game_env.module
    card["week"]("thaw_standard_saved")
    m.render()
    game_env.region.round_number = 25
    m.render()
    text, done, note = card["reports"][-1]
    assert done is False and "past round 24" in text and "Nothing is lost" in note


def test_a_week_already_done_shows_done_and_checks_nothing(game_env, card):
    card["week"]("thaw_severe_calm", done=True)
    game_env.module.render()
    assert card["reports"][-1] == ("", True, "") and game_env.module.runstate.difficulty == "standard"


def test_every_modifier_is_checked_and_applied_and_the_save_is_unchanged(game_env, card):
    m = game_env.module
    assert set(m.WEEKLY_PRESETS) == set(m.weekly_adapter.checks) == set(m.weekly_adapter.applies)
    assert set(m.WEEKLY_PRESETS.values()) <= set(m.DIFFICULTY_KEYS)
    card["week"]("thaw_severe_calm")
    m.render()
    assert "weekly" not in str(m.get_state()).lower()
