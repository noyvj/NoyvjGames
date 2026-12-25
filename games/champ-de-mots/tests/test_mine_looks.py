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
    assert "mine" not in module.get_state()
