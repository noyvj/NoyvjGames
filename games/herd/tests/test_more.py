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


def test_three_computer_farms_each_suit_a_different_lever(game_env):
    import herd_nature

    for number in range(80):
        farms = herd_nature.visit_farms(number)
        strongest = {max(f["effect"], key=f["effect"].get) for f in farms}
        assert strongest == set(herd_nature.LEVERS) and len({f["name"] for f in farms}) == 3
        assert farms == herd_nature.visit_farms(number)


def test_best_cut_matches_every_possible_plan(game_env):
    import itertools

    import herd_nature

    farms = herd_nature.visit_farms(3)
    slots = [(i, lever) for i in range(3) for lever in herd_nature.LEVERS]
    most = 0.0
    for picks in itertools.combinations_with_replacement(slots, herd_nature.EFFORT):
        plan = [{}, {}, {}]
        for i, lever in picks:
            plan[i][lever] = plan[i].get(lever, 0) + 1
        most = max(most, herd_nature.methane_cut(farms, plan))
    assert abs(most - herd_nature.best_cut(farms)) < 1e-9


def test_a_visit_counts_farms_helped_and_moves_on(game_env):
    import herd_more

    assert not json.loads(herd_more.officer_send('[{"feed": 2}, {}, {}]'))["ok"]
    assert not json.loads(herd_more.officer_send("nonsense"))["ok"]
    sent = json.loads(herd_more.officer_send('[{"feed": 2}, {"caps": 2}, {"capture": 1}]'))
    assert sent["ok"] and sent["text"].startswith("★")
    officer = _state()["officer"]
    assert officer["visit"] == 2 and officer["helped"] == 3 and officer["best_stars"] >= 1


def test_the_night_pasture_counts_visits_and_cows(game_env):
    import herd_more

    herd_more.night_visit()
    assert "resting" in json.loads(herd_more.night_count())["text"]
    game_env.module.farm.funds = 500
    for _ in range(3):
        game_env.module.farm.grow_herd()
    herd_more.night_count()
    night = _state()["night"]
    assert night["visits"] == 1 and night["counted"] == 3 and night["herd"] == 3 and night["haze"] == 0
