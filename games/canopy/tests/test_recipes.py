"""R4-PC-28: recipes need finds or planted kinds and use nothing up."""
import json


def test_a_recipe_waits_for_what_it_needs(game_env):
    m = game_env.module
    assert m.recipe_make("Mushroom ink") is False and m.recipe_make("Nonsense") is False
    game_env.local_storage.setItem(m.FINDS_STORAGE_KEY, json.dumps({"found": 4}))
    assert m.recipe_make("Mushroom ink") is True and m.recipe_make("Mushroom ink") is False
    assert m.finds_found() == 4
    state = json.loads(m.recipes_json())
    assert state["made"] == 1 and state["total"] == 12
    needed = {name for _n, needs in m.RECIPES for name in needs.get("find", ())}
    assert needed <= set(m.FOREST_FLOOR_FINDS)


def test_planting_opens_recipes(game_env):
    m = game_env.module
    m.grove_add("planted_kinds", "meadow")
    assert m.recipe_make("Meadow tea") is True
