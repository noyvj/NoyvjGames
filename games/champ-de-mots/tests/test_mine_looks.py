"""R4-PN looks and company (champ_mine_looks.py)."""


def test_moonlit_is_a_device_preference_that_marks_the_farm(game_env, monkeypatch):
    module = game_env.module
    store = {}
    monkeypatch.setattr(module, "pref_get", lambda key, default=None: store.get(key, default))
    monkeypatch.setattr(module, "pref_set", lambda key, value: store.__setitem__(key, str(value)))
    assert game_env.elements["farm"].getAttribute("data-look") == "usual"
    module.set_farm_look("moonlit")
    module.render()
    assert game_env.elements["farm"].getAttribute("data-look") == "moonlit"
    module.set_farm_look("nonsense")
    assert module.farm_look() == "moonlit"
    module.set_farm_look("hydroponic")
    module.render()
    assert game_env.elements["farm"].getAttribute("data-look") == "hydroponic"
    assert "mine" not in module.get_state()


def test_robot_eyes_follow_growth_and_wilting(game_env):
    module, state = game_env.module, game_env.state
    assert module.robot_mood() == "calm"
    plot = state.plots[0]
    module.water_plot(plot)
    module.render()
    assert module.robot_mood() == "grow"
    assert game_env.elements["mine-robot"].getAttribute("data-mood") == "grow"
    state.advance_day(10)
    assert module.robot_mood() == "wilt"


def test_the_crow_is_off_until_asked_and_notices_a_miss(game_env, monkeypatch):
    module, state = game_env.module, game_env.state
    store = {}
    looks = __import__("champ_mine_looks")
    monkeypatch.setattr(looks, "pref_get", lambda key, default=None: store.get(key, default))
    module.render()
    assert "mine-crow" not in [c.id for c in game_env.elements["mine-strip"].children]
    store[looks.PREF_CROW] = "1"
    state.review(state.plots[0].plot_id, False)
    assert module.crow_line() == module.CROW_MISSED
    module.render()
    assert "mine-crow" in [c.id for c in game_env.elements["mine-strip"].children]


def test_calm_farm_marks_the_farm_and_hides_only_by_style(game_env, monkeypatch):
    module = game_env.module
    store = {}
    looks = __import__("champ_mine_looks")
    monkeypatch.setattr(looks, "pref_get", lambda key, default=None: store.get(key, default))
    module.render()
    assert game_env.elements["farm"].getAttribute("data-calm") == "0"
    store[looks.PREF_CALM] = "1"
    module.render()
    assert game_env.elements["farm"].getAttribute("data-calm") == "1"
