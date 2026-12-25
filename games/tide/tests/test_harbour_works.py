"""R4-TI harbour works."""
import copy


def click(env, action, arg=""):
    handled, sentence = env.module.handle_harbour(action, arg)
    env.module.render()
    return handled, sentence


def test_quota_default_changes_nothing_and_heavy_fishing_thins_the_stock(game_env):
    state = game_env.state
    assert state.coast_fishing_factor() == 1.0 and state.harbour == {}
    assert click(game_env, "quota:set", "5")[0]
    state.capacity["output"] = 2
    before = state.funds
    state.advance_season()
    assert state.funds == before + 2 * 6 * 1.5 and state.harbour["stock"] == 88.0
    for _ in range(6):
        state.advance_season()
    assert state.stock_factor() < 1.0
    state.set_quota(1)
    low = state.harbour["stock"]
    state.advance_season()
    assert state.harbour["stock"] == low + 8


def test_quota_is_saved_only_when_changed_and_old_saves_load(game_env):
    m = game_env.module
    assert "harbour" not in m.get_state()
    game_env.state.set_quota(4)
    data = m.get_state()
    assert data["harbour"] == {"quota": 4}
    old = copy.deepcopy(data)
    del old["harbour"]
    m.load_state(old)
    assert game_env.state.harbour == {}
    m.load_state({**data, "harbour": {"quota": 99, "stock": "x"}})
    assert game_env.state.harbour == {"quota": 5}


def test_quota_is_locked_in_a_daily_run(game_env):
    game_env.state.daily = {"date": "2026-01-01"}
    assert game_env.state.set_quota(5) is False
