"""R4-PC-9: the field notebook fills as things are discovered."""
import json


def test_pages_fill_with_discoveries(game_env):
    m = game_env.module
    state = json.loads(m.notebook_json())
    assert state["drawn"] == 0 and state["total"] == len(state["pages"]) == 22 and all(not p["caption"] for p in state["pages"])
    m.plots_with_wildlife_ever.add(0)
    game_env.local_storage.setItem(m.FINDS_STORAGE_KEY, json.dumps({"found": 11}))
    m.cross_section_json(0)
    done = {p["id"] for p in json.loads(m.notebook_json())["pages"] if p["done"]}
    assert done == {"owl", "mushroom", "feather", "roots"}
