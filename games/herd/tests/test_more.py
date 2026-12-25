"""R4-PH: the More to do extras (field notebook, night pasture, farm visits, barn robots)."""
import json


def _state():
    import herd_more

    return json.loads(herd_more.more_state())


def test_a_fresh_farm_has_an_empty_notebook(game_env):
    notebook = _state()["notebook"]
    assert notebook["seen"] == 0 and notebook["of"] == 12 and notebook["new"] == []


def test_animals_come_back_with_gentler_choices_and_stay(game_env):
    farm = game_env.module.farm
    farm.funds = 500
    farm.invest_decoupling("capture")
    first = _state()["notebook"]
    assert set(first["new"]) == {"hare", "frog"} and first["percent"] == round(200 / 12)
    farm.decoupling_investment["capture"] = 0
    later = _state()["notebook"]
    assert later["new"] == [] and later["seen"] == 2


def test_a_broken_record_reads_as_empty_and_the_save_is_untouched(game_env):
    import herd_more

    game_env.module.farm.funds = 500
    before = game_env.module.get_state()
    herd_more._write_local_storage_item(herd_more.STORE_KEY, "not json")
    assert _state()["notebook"]["seen"] == 0
    assert game_env.module.get_state() == before
