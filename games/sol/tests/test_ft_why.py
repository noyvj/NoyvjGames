"""R4-SO-1: the bottleneck line, and the shared feature base it rides on."""
import json


def test_an_empty_world_says_nothing_mines_yet(game_env):
    m = game_env.module
    worlds = json.loads(m.ft_data("why"))["worlds"]
    assert [w["key"] for w in worlds] == ["Earth"]
    assert "Nothing here mines" in worlds[0]["text"] and worlds[0]["selector"] == "#click-button"
    game_env.earth["resource_count"] = 50
    assert json.loads(m.ft_data("why"))["worlds"][0]["selector"] == "#buy-generator-button"


def test_dead_ecology_is_named_first(game_env):
    m = game_env.module
    game_env.earth.update(generator_count=3, ecology_health=0.0, resource_count=100)
    entry = m.bottleneck("Earth")
    assert "halted" in entry["text"] and entry["button"] == "buy-recycler-button"


def test_sky_cities_name_the_mars_shortfall(game_env):
    m = game_env.module
    game_env.module.planet_state["JupiterMoons"].update(generator_count=2, recycler_count=2)
    assert "waiting on" in m.bottleneck("JupiterMoons")["text"]
    assert m.bottleneck("JupiterMoons")["world"] == "Mars"


def test_saved_fields_appear_only_when_not_default(game_env):
    import sol_ft

    sol_ft.field("demo_list", list, sol_ft.clean_ids({"a", "b"}))
    assert "demo_list" not in game_env.module.get_state()
    sol_ft.state["demo_list"] = ["a"]
    data = game_env.module.get_state()
    assert data["demo_list"] == ["a"]
    data["demo_list"] = ["b", "zzz", "b", 3]
    game_env.module.load_state(data)
    assert sol_ft.state["demo_list"] == ["b"]
    del data["demo_list"]
    game_env.module.load_state(data)
    assert sol_ft.state["demo_list"] == []


def test_trade_map_lists_each_route(game_env):
    m = game_env.module
    assert json.loads(m.ft_data("trade"))["flows"] == []
    game_env.earth["trade_routes"] = {"Mars": 4}
    flow = json.loads(m.ft_data("trade"))["flows"][0]
    assert flow["from"] == "Earth" and flow["to"] == "Mars" and flow["routes"] == 4 and flow["rate"] == 2.0


def test_finished_worlds_collapse_and_preview_names_the_unlocks(game_env):
    m = game_env.module
    assert "Earth green" in m.finishing_unlocks("Earth") and "Terraformer" in m.finishing_unlocks("Earth")
    m.planet_state["Mars"]["terraform_progress"] = 100.0
    assert m._collapsed("Mars") and not m._collapsed("Earth")
    m.prefs["expanded"].add("Mars")
    assert not m._collapsed("Mars")
    m.prefs["expanded"].discard("Mars")
    m.ui_set_collapse(False)
    assert not m._collapsed("Mars")
    m.ui_set_collapse(True)
