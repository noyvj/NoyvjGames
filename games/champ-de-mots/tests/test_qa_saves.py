"""QA-2 (2026-12-27): a save that was edited by hand (or damaged) never stops the farm from drawing, saving or being
watered. Bad values are dropped or held in range; good ones load exactly as written."""
import json
import math

import pytest

PLOT = "fren151-w1-phon001-i00"
GOOD = {"ease_factor": 2.7, "interval_days": 3, "last_reviewed": 0, "next_due": 3, "correct_streak": 2,
        "stage": "budding", "in_weeds": False, "last_watered": 0}

BAD_SAVES = [
    {"current_day": float("nan")}, {"current_day": {}}, {"current_day": "4"}, {"current_day": float("inf")},
    {"current_day": -3}, {"current_day": 1e308},
    {"error_patterns": ["a"]}, {"error_patterns": float("inf")}, {"error_patterns": {"other": "many"}},
    {"plots": [[1, 2]]}, {"plots": "all"}, {"plots": {PLOT: "7"}}, {"plots": {PLOT: [1]}},
] + [
    {"plots": {PLOT: dict(GOOD, **{key: value})}}
    for key in ("ease_factor", "interval_days", "last_reviewed", "next_due", "correct_streak", "stage", "in_weeds")
    for value in (float("nan"), float("inf"), 1e308, -5, "x", [1], {"a": 1}, None)
]


@pytest.mark.parametrize("data", BAD_SAVES, ids=lambda d: json.dumps(d)[:60])
def test_a_damaged_save_still_draws_saves_and_waters(game_env, data):
    module = game_env.module
    assert module.load_state(data) is True
    module.render()
    json.dumps(module.get_state(), allow_nan=False)
    module.resume_note()
    plot = module.state.plots_by_id[PLOT]
    module.water_plot(plot)
    module.state.review(PLOT, True)
    module.state.advance_day()
    module.state.next_due_plot()
    module.render()
    assert math.isfinite(plot.ease_factor) and plot.stage in module.STAGE_RANK
    json.dumps(module.get_state(), allow_nan=False)


@pytest.mark.parametrize("data", [None, [], "save", 4])
def test_something_that_is_not_a_save_changes_nothing(game_env, data):
    module = game_env.module
    module.state.review(PLOT, True)
    before = module.get_state()
    assert module.load_state(data) is False
    assert module.get_state() == before


def test_a_good_record_loads_exactly_as_written(game_env):
    module = game_env.module
    record = dict(GOOD, ease_factor=2.55, interval_days=17, next_due=40, last_reviewed=23, correct_streak=4,
                  stage="automated", in_weeds=True, last_watered=23)
    module.load_state({"current_day": 30, "plots": {PLOT: record}, "error_patterns": {"accent": 2, "typo": 0}})
    state = module.get_state()
    assert state["plots"][PLOT] == record
    assert state["current_day"] == 30 and state["error_patterns"] == {"accent": 2, "typo": 0}


ODD_DIGITS = ["\u00b2", "9" * 5000, "1" * 9]


@pytest.mark.parametrize("odd", ODD_DIGITS, ids=("superscript", "very-long", "long"))
def test_odd_numbers_in_typed_codes_and_saves_are_refused_not_crashed_on(game_env, odd):
    # QA-2: str.isdigit() accepts "²", which int() then rejects, and int() refuses thousands of digits
    module = game_env.module
    import champ_mine_friends

    assert champ_mine_friends.read_code(f"DUET-{odd}-ABCDE") is None
    assert champ_mine_friends.add_cheer(f"CHEER-{odd}") is False
    assert module.load_state({"week_play": {odd: {"blitz": 1}}, "voyage": {"best": {odd: 1}}}) is True
