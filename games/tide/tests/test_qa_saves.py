"""QA-2: bugs found by loading odd, old and hand-edited saves, and by undoing across loads."""

import json

import pytest


def play(game_env, seasons=4):
    for _ in range(seasons):
        game_env.module.state.invest("output")
        game_env.advance_season()
    return json.loads(json.dumps(game_env.module.get_state()))


HOSTILE = ["abc", None, -1e12, float("inf"), float("nan"), True, [], {}, [1, "a"], [None], {"a": 1}]


@pytest.mark.parametrize("key", [
    "season", "funds", "capacity", "acidity", "acidity_history", "sea_level", "cumulative_damage",
    "undampened_damage_total", "damage_log", "ticker_log", "ticker_full_history", "fish_yield_history",
    "baseline_season", "baseline_sea_level", "baseline_damage", "min_fish_yield_ever", "max_acidity_ever",
    "max_funds_ever", "trend_flattening_announced",
])
def test_a_hand_edited_core_value_never_breaks_the_game(game_env, key):
    base = play(game_env)
    for bad in HOSTILE:
        game_env.module.load_state(base)
        data = dict(base)
        data[key] = bad
        game_env.module.load_state(data)
        json.dumps(game_env.module.get_state(), allow_nan=False)
        game_env.advance_season()
        game_env.module.state.invest("reduction")
        game_env.module.render()


def test_hostile_entries_inside_capacity_and_the_logs_are_dropped(game_env):
    base = play(game_env)
    data = dict(base, capacity={"output": "9", "reduction": -4, "adaptation": float("nan")},
                acidity_history=[1.0, "x", None, 2.0], damage_log=[[], 3.0], fish_yield_history=["a", 0.5],
                ticker_log=[7, "A real line"], ticker_full_history=[None, "Another line"])
    game_env.module.load_state(data)
    state = game_env.module.state
    assert state.capacity == {"output": base["capacity"]["output"], "reduction": 0, "adaptation": base["capacity"]["adaptation"]}
    assert state.acidity_history == [1.0, 2.0] and state.damage_log == [3.0] and state.fish_yield_history == [0.5]
    assert state.ticker_log == ["A real line"] and state.ticker_full_history == ["Another line"]
    game_env.advance_season()


def test_a_good_save_round_trips_unchanged(game_env):
    base = play(game_env, 9)
    assert game_env.module.load_state(json.loads(json.dumps(base)))
    assert json.loads(json.dumps(game_env.module.get_state())) == base


def test_names_and_messages_from_a_save_are_shown_as_text(game_env):
    base = play(game_env)
    nasty = '<img src=x onerror=alert(1)>'
    data = dict(base, settlement_name=nasty, ticker_log=[nasty], ticker_full_history=[nasty],
                chronicle=[{"season": 1, "text": nasty}])
    game_env.module.load_state(data)
    for element in ("ticker-log", "ticker-history-list", "settlement-chronicle"):
        html = game_env.elements[element].innerHTML
        assert "<img" not in html and "&lt;img" in html, element


def test_loading_a_save_drops_the_rewind_to_the_run_it_replaced(game_env):
    other = play(game_env, 9)
    game_env.module.load_state(dict(other, season=1))
    game_env.module.on_advance_season()
    game_env.module.load_state(json.loads(json.dumps(other)))
    assert not game_env.module.can_rewind()
    assert game_env.module.rewind_season() is False
    assert game_env.module.state.season == other["season"]


def test_replaying_a_checkpoint_does_not_give_the_spent_rewind_back(game_env):
    game = game_env.module
    play(game_env, 2)
    game.state.set_checkpoint()
    game.on_advance_season()
    assert game.rewind_season() is True
    game.on_advance_season()
    assert game.replay_from_checkpoint() is True
    assert game.state.rewind_used is True


def test_rewinding_after_a_planner_commit_retracts_that_commit_only(game_env):
    game = game_env.module
    game.on_advance_season()
    season = game.state.season
    game.on_planner_commit()
    assert game.state.season == season + 1
    assert game.rewind_season() is True
    assert game.state.season == season


def test_a_batch_that_cannot_start_keeps_the_last_advance_rewindable(game_env, monkeypatch):
    game = game_env.module
    game.on_advance_season()
    season = game.state.season
    monkeypatch.setattr(type(game.state), "attention_reasons", lambda self: [("x", "a deal is waiting")])
    game.on_advance_x5()
    assert game.state.season == season and game.can_rewind()


@pytest.mark.parametrize("patch", [
    {"output_mix": {}}, {"sea_scenario": {"a": 1}}, {"crew": [[1], {}]}, {"sightings": [{}]},
    {"pinned_goal": {"id": []}}, {"harbour": {"storm_wrack": [{}, [1]]}},
    {"storm_log": [{"season": float("inf"), "surge": 1, "taken": 1, "blocked": 0}]},
    {"checkpoint": {"season": 2, "funds": float("inf"), "capacity": {"output": float("inf")}}},
])
def test_odd_shapes_inside_a_save_are_dropped_not_fatal(game_env, patch):
    base = play(game_env)
    assert game_env.module.load_state(dict(base, **patch))
    json.dumps(game_env.module.get_state(), allow_nan=False)
    game_env.advance_season()


def test_a_town_meeting_wall_that_completes_the_top_tier_counts_like_a_built_one(game_env):
    game = game_env.module
    state = game.state
    top = game.ADAPTATION_TIERS[-1]["threshold"]
    state.season, state.capacity["adaptation"], state.funds = 6, top - 1, 100
    assert state.meeting_open() and state.meeting_choose("residents")
    assert state.current_tier_index() == len(game.ADAPTATION_TIERS) - 1
    assert state.fortified_in_time_earned and state.maxtier_actions is not None
    assert any("Adaptation upgraded" in m for m in state.ticker_log)


def test_a_fresh_save_is_written_out_exactly_as_it_was_read(game_env):
    base = json.dumps(game_env.module.get_state(), sort_keys=True)
    play(game_env)
    game_env.module.load_state(json.loads(base))
    now = game_env.module.get_state()
    now.pop("keep", None)  # keepsakes belong to the browser: a load only ever adds to them
    assert json.dumps(now, sort_keys=True) == base
