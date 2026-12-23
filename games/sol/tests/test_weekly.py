"""Z-6: SOL's side of the weekly hub-wide challenge. The modifiers are two snapshot goals read from Earth's own numbers
("all of these hold at the same moment"), checked about once a second once the player has taken the challenge on; the card
lists every condition with its current number, the week is recorded when they all hold, and a Scarcity Run is never judged."""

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


def test_nothing_happens_when_it_is_not_sols_week(game_env, card):
    m = game_env.module
    assert m.weekly_adapter.sync() is None
    card["week"]("grid_level_coal_town")
    assert m.weekly_adapter.sync() is None
    assert card["reports"] == []


def test_the_card_shows_without_judging_a_game_not_taken_on(game_env, card):
    card["week"]("sol_lean_earth", accepted=False)
    game_env.module.weekly_adapter.sync()
    assert card["reports"] == [("", False, "")] and card["finished"] == 0


def test_the_lean_earth_card_lists_every_condition_with_its_number(game_env, card):
    m = game_env.module
    card["week"]("sol_lean_earth")
    game_env.earth.update(terraform_progress=32.4, generator_count=4, recycler_count=1, ecology_health=91.0)
    m.weekly_adapter.sync()
    text, done, note = card["reports"][-1]
    assert done is False and note == ""
    assert text == ("○ Earth terraformed 32% (need 50%); ✓ 4 Auto-Miners (at most 6); "
                    "○ 1 Recyclers (at least 3); ✓ ecology 91% (at least 80%).")


def test_lean_earth_is_done_when_all_four_hold_at_once(game_env, card):
    m = game_env.module
    card["week"]("sol_lean_earth")
    game_env.earth.update(terraform_progress=50.0, generator_count=6, recycler_count=3, ecology_health=80.0)
    m.weekly_adapter.sync()
    assert card["reports"][-1][1] is True and card["finished"] == 1


def test_one_condition_short_is_not_done_and_never_says_missed(game_env, card):
    m = game_env.module
    card["week"]("sol_lean_earth")
    game_env.earth.update(terraform_progress=60.0, generator_count=7, recycler_count=3, ecology_health=95.0)
    m.weekly_adapter.sync()
    text, done, note = card["reports"][-1]
    assert done is False and card["finished"] == 0 and "○ 7 Auto-Miners (at most 6)" in text
    assert "missed" not in (text + note).lower()


def test_the_green_economy_goal(game_env, card):
    m = game_env.module
    card["week"]("sol_green_economy")
    game_env.earth.update(terraform_progress=29.0, generator_count=5, recycler_count=0, ecology_health=92.0)
    m.weekly_adapter.sync()
    assert card["reports"][-1][1] is False
    game_env.earth["terraform_progress"] = 30.0
    m.weekly_adapter.sync()
    assert card["reports"][-1][1] is True and card["finished"] == 1


def test_a_scarcity_run_is_never_judged(game_env, card):
    m = game_env.module
    card["week"]("sol_green_economy")
    game_env.earth.update(terraform_progress=90.0, generator_count=9, ecology_health=99.0)
    m.runstate._scarcity = {"date": "2026-12-23"}
    m.weekly_adapter.sync()
    assert card["reports"][-1][1] is False and "Scarcity Run" in card["reports"][-1][0] and card["finished"] == 0


def test_the_check_runs_once_a_second_from_the_tick(game_env, card):
    m = game_env.module
    card["week"]("sol_green_economy")
    before = len(card["reports"])
    m.runstate.total_ticks = 0
    m.tick()                                  # tick 1: not a whole second
    assert len(card["reports"]) == before
    m.runstate.total_ticks = 9
    m.tick()                                  # tick 10
    assert len(card["reports"]) == before + 1


def test_a_week_already_done_shows_done_and_checks_nothing(game_env, card):
    card["week"]("sol_lean_earth", done=True)
    game_env.module.weekly_adapter.sync()
    assert card["reports"][-1] == ("", True, "")


def test_every_modifier_is_checked_and_the_save_is_unchanged(game_env, card):
    m = game_env.module
    assert set(m.WEEKLY_MODIFIERS) == set(m.weekly_adapter.checks)
    card["week"]("sol_lean_earth")
    m.weekly_adapter.sync()
    assert "weekly" not in str(m.get_state()).lower()
