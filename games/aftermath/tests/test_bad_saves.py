"""QA-2: a damaged or hand-edited save is refused whole; the run being played is never half replaced."""

import copy

import pytest


def _played(game_env):
    game_env.invest_resilience()
    game_env.resolve_event()
    return game_env.module.get_state()


@pytest.mark.parametrize("key, value", [
    ("resources", "lots"),
    ("resources", None),
    ("resources", float("nan")),
    ("resources", True),
    ("damage_taken", float("inf")),
    ("event_index", -1),
    ("event_index", 1.5),
    ("run_number", "two"),
    ("resilience_capacity", []),
    ("growth_capacity", "3"),
    ("event_log", None),
    ("event_log", ["flood"]),
    ("event_log", [{"type": "meteor", "damage": 1}]),
    ("event_log", [{"type": "flood"}]),
    ("event_log", [{"type": "flood", "damage": 1, "severity": "high"}]),
])
def test_a_damaged_field_is_refused_and_the_run_is_left_alone(game_env, key, value):
    broken = copy.deepcopy(_played(game_env))
    broken[key] = value
    game_env.invest_resilience()
    before = game_env.module.get_state()
    run = game_env.run
    with pytest.raises(ValueError):
        game_env.module.load_state(broken)
    assert game_env.run is run
    assert game_env.module.get_state() == before


@pytest.mark.parametrize("key", [
    "run_number", "event_index", "resources", "resilience_capacity", "growth_capacity", "damage_taken", "event_log",
])
def test_a_missing_field_raises_and_the_run_is_left_alone(game_env, key):
    broken = copy.deepcopy(_played(game_env))
    del broken[key]
    run = game_env.run
    with pytest.raises(KeyError):
        game_env.module.load_state(broken)
    assert game_env.run is run


def test_a_field_only_the_page_reads_cannot_leave_a_half_drawn_run(game_env):
    broken = copy.deepcopy(_played(game_env))
    broken["event_log"][0]["citizens"] = 5
    before = game_env.module.get_state()
    run = game_env.run
    try:
        game_env.module.load_state(broken)
    except (TypeError, AttributeError, ValueError, KeyError):
        assert game_env.run is run and game_env.module.get_state() == before
    else:  # accepted: the whole run loaded, not half of it
        assert game_env.module.get_state()["event_log"] == broken["event_log"]


def test_whole_numbers_written_as_floats_and_an_entry_without_a_severity_still_load(game_env):
    snapshot = copy.deepcopy(_played(game_env))
    for key in ("run_number", "event_index", "resilience_capacity", "growth_capacity"):
        snapshot[key] = float(snapshot[key])
    del snapshot["event_log"][0]["severity"]
    given = copy.deepcopy(snapshot)
    game_env.module.load_state(snapshot)
    assert game_env.run.event_index == 1 and isinstance(game_env.run.event_index, int)
    assert game_env.run.event_log[0]["severity"] == 1.0
    assert snapshot == given  # the caller's dict is not changed
