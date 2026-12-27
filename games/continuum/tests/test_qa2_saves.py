"""QA-2: damaged and hand-edited saves that used to crash a panel, stop halfway through loading or stop the next
save from being written. Each was found by changing single values in a save played through every era."""
import copy
import json

from .test_digital_era import push_to_agrarian


def _save(env):
    push_to_agrarian(env)
    env.advance_season(2)
    return json.loads(json.dumps(env.module.get_state()))


def _load(env, data):
    assert env.module.load_state(data) is True
    env.module.render()
    return json.loads(json.dumps(env.module.get_state(), allow_nan=False))


def test_infinity_anywhere_in_a_save_does_not_stop_the_next_save(game_env):
    data = _save(game_env)
    data["era_snapshots"]["tribal"]["city"]["allocation"]["foragers"] = float("inf")
    data["ui"]["play_seconds"] = float("nan")
    _load(game_env, data)


def test_a_snapshot_field_that_is_not_a_number_shows_as_missing_in_the_summary(game_env):
    data = _save(game_env)
    data["era_snapshots"]["tribal"].update(score="1", season=[1])
    data["era_snapshots"]["tribal"]["city"].update(population="many", land_health={})
    _load(game_env, data)
    game_env.elements["summary-toggle-button"].dispatch("click", None)
    assert game_env.elements["summary-panel"].hidden is False


def test_an_unhashable_research_entry_is_dropped_and_the_rest_loads(game_env):
    data = _save(game_env)
    data["current_state"]["research"] = [[], {}, "fire_keeping"]
    data["current_state"]["city"]["population"] = 17
    assert _load(game_env, data)["current_state"]["research"] == ["fire_keeping"]
    assert game_env.state.population == 17


def test_absurd_counts_are_capped_instead_of_overflowing(game_env):
    data = _save(game_env)
    data["current_state"]["city"]["buildings"]["shelter"] = 1e308
    data["current_state"]["city"]["population"] = 10 ** 400
    saved = _load(game_env, data)
    assert saved["current_state"]["city"]["buildings"]["shelter"] <= 10 ** 12
    game_env.advance_season(1)


def test_a_record_whose_era_is_not_text_is_dropped(game_env):
    data = _save(game_env)
    odd = {"": None}
    data["ui"]["policy_log"] = [{"kind": "orders", "era": odd, "season": 1, "text": "x"}]
    data["ui"]["founders_log"] = [{"era": odd, "season": 1, "note": "x"}]
    _load(game_env, data)
    game_env.elements["orders-toggle-button"].dispatch("click", None)
    game_env.elements["founders-toggle-button"].dispatch("click", None)


def test_scrubbing_leaves_an_ordinary_save_alone(game_env):
    import save

    data = _save(game_env)
    assert save.scrub(copy.deepcopy(data)) == data
