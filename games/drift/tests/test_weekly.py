"""Z-6: Drift's side of the weekly hub-wide challenge. The modifiers are three of Drift's own difficulty tiers with a round
limit for a milestone the region already tracks (Thriving, or a net-positive integration); taking the challenge on picks the
tier where Drift allows it, the progress line reads the region's own milestone rounds, and the week is recorded as done only
when the milestone came in time on that tier."""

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
        box["status"] = {"week": "2026-W53", "modifier": modifier, "title": "t", "accepted": accepted, "done": done}

    box["week"] = week
    return box


def _play(env, rounds):
    for _ in range(rounds):
        for kind in ("services", "housing", "infrastructure", "services", "housing"):
            for _ in range(3):
                if not env.region.invest(kind):
                    break
        env.advance_round()


def test_nothing_happens_when_it_is_not_drifts_week(game_env, card):
    m = game_env.module
    assert m.weekly_adapter.sync() is None
    card["week"]("grid_level_coal_town")
    assert m.weekly_adapter.sync() is None
    assert card["reports"] == [] and m.current_tier_id() == "gentle"


def test_the_card_shows_without_judging_a_run_not_taken_on(game_env, card):
    card["week"]("drift_standard_thriving", accepted=False)
    game_env.module.weekly_adapter.sync()
    assert card["reports"] == [("", False, "")]
    assert game_env.module.current_tier_id() == "gentle" and card["finished"] == 0


def test_taking_it_on_picks_the_tier_once(game_env, card):
    m = game_env.module
    card["week"]("drift_standard_thriving")
    m.render()
    assert m.current_tier_id() == "standard"
    text, done, note = card["reports"][-1]
    assert done is False and text.startswith("Standard tier: round 1.") and "Standard tier was chosen for you" in note
    assert m.weekly_adapter.just_applied is False


def test_demanding_is_chosen_before_round_one(game_env, card):
    m = game_env.module
    card["week"]("drift_demanding_thriving")
    m.render()
    assert m.current_tier_id() == "demanding" and game_env.region.crisis_start_enabled is True
    assert "Demanding tier was chosen for you" in card["reports"][-1][2]


def test_demanding_after_round_one_cannot_be_chosen_and_says_so(game_env, card):
    m = game_env.module
    game_env.advance_round()
    card["week"]("drift_demanding_thriving")
    m.render()
    assert m.current_tier_id() == "gentle"
    assert "only be chosen before round 1" in card["reports"][-1][2]


def test_reaching_thriving_in_time_on_the_tier_records_the_week(game_env, card):
    m = game_env.module
    card["week"]("drift_standard_thriving")
    m.render()
    _play(game_env, 15)
    assert game_env.region.thriving_round is not None and game_env.region.thriving_round <= 16
    m.render()
    text, done, note = card["reports"][-1]
    assert done is True and "Thriving reached in round" in text and card["finished"] >= 1


def test_the_wrong_tier_does_not_count_and_the_text_says_which_to_choose(game_env, card):
    m = game_env.module
    card["week"]("drift_rigorous_net_positive")
    m.render()
    m.apply_tier("gentle")
    _play(game_env, 14)
    m.render()
    text, done, _ = card["reports"][-1]
    assert done is False and card["finished"] == 0 and "needs the Rigorous tier" in text


def test_past_the_limit_is_stated_kindly_and_never_as_missed(game_env, card):
    m = game_env.module
    card["week"]("drift_demanding_thriving")
    m.render()
    game_env.region.round_number = 13
    game_env.region.thriving_round = None
    m.render()
    text, done, note = card["reports"][-1]
    assert done is False and "past the round 12 limit" in text and "Nothing is lost" in note
    assert "missed" not in (text + note).lower()


def test_a_week_already_done_shows_done_and_checks_nothing(game_env, card):
    card["week"]("drift_standard_thriving", done=True)
    game_env.module.render()
    assert card["reports"][-1] == ("", True, "") and game_env.module.current_tier_id() == "gentle"


def test_every_modifier_names_a_real_tier_and_the_save_is_unchanged(game_env, card):
    m = game_env.module
    assert set(m.WEEKLY_MODIFIERS) == set(m.weekly_adapter.checks) == set(m.weekly_adapter.applies)
    assert {parts[0] for parts in m.WEEKLY_MODIFIERS.values()} <= set(m.TIER_BY_ID)
    card["week"]("drift_standard_thriving")
    m.render()
    assert "weekly" not in str(m.get_state()).lower()
