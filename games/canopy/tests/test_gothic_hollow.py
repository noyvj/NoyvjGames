"""R4-PC-10: Gothic Hollow is a level with the ordinary rules and its own look."""


def test_it_is_a_level_with_the_normal_rules(game_env):
    m = game_env.module
    spec = m.LEVEL_SPECS["gothic_hollow"]
    assert set(spec) == {"title", "goal", "requires"} and m.LEVEL_ORDER[-1] == "gothic_hollow"
    assert m.level_lock_reason("gothic_hollow")
    m.levels_state["done"] = ["wren_hollow"]
    assert m.level_lock_reason("gothic_hollow") == ""
