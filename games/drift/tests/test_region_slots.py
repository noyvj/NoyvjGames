"""I-6: three region slots."""

import json


def _play(game_env, rounds, kind="services"):
    for _ in range(rounds):
        game_env.invest(kind)
        game_env.advance_round()


def test_an_old_save_and_a_fresh_game_have_no_slot_key(game_env):
    assert "region_slots" not in game_env.module.get_state()


def test_switching_keeps_both_regions_exactly(game_env):
    m = game_env.module
    region = game_env.region
    region.region_name = "Harbour"
    _play(game_env, 4)
    first = m.get_state()
    assert m.switch_slot("1").startswith("Now playing Region 2, round 1")
    assert region.round_number == 1 and region.funds == 300 and region.total_capacity() == 0 and region.region_name == ""
    _play(game_env, 2, "housing")
    funds = region.funds
    assert "Harbour" in m.switch_slot("0")
    back = m.get_state()
    for key in ("round_number", "funds", "capacity", "wellbeing_log", "decision_log", "region_name"):
        assert back[key] == first[key], key
    m.switch_slot("1")
    assert region.round_number == 3 and region.funds == funds


def test_a_second_region_can_start_in_crisis_and_the_first_stays_standard(game_env):
    m = game_env.module
    region = game_env.region
    m.switch_slot("2")
    region.set_crisis_start(True)
    m.switch_slot("0")
    assert region.crisis_start_enabled is False and region.funds == 300
    m.switch_slot("2")
    assert region.crisis_start_enabled is True


def test_the_tags_and_systems_stay_with_their_own_region(game_env):
    m = game_env.module
    m.handle_action("toggle:seasons")
    assert m.assisted_run is True
    m.switch_slot("1")
    assert m.assisted_run is False and game_env.region.seasons_enabled is False
    m.switch_slot("0")
    assert m.assisted_run is True and game_env.region.seasons_enabled is True


def test_nonsense_and_the_current_slot_do_nothing(game_env):
    m = game_env.module
    for number in ("0", "3", "-1", "x", ""):
        assert m.switch_slot(number) == ""
    assert "region_slots" not in m.get_state()


def test_the_slots_ride_the_save_and_an_old_save_clears_them(game_env):
    m = game_env.module
    _play(game_env, 3)
    m.switch_slot("1")
    _play(game_env, 1)
    state = json.loads(json.dumps(m.get_state()))
    assert state["region_slots"]["active"] == 1
    assert "region_slots" not in state["region_slots"]["parked"]["0"]["state"]
    old = {k: v for k, v in state.items() if k != "region_slots"}
    assert m.load_state(old) and m.slots == {"active": 0, "parked": {}}
    assert m.load_state(state) and m.slots["active"] == 1
    m.switch_slot("0")
    assert game_env.region.round_number == 4


def test_damaged_slot_data_is_dropped(game_env):
    m = game_env.module
    bad = {"region_slots": {"active": 9, "parked": {"1": "x", "2": {"state": {}, "round": "no", "name": 4}}}}
    assert m.load_state(bad)
    assert m.slots["active"] == 0 and list(m.slots["parked"]) == [2] and m.slots["parked"][2]["round"] == 1


def test_the_bar_names_the_slots(game_env):
    m = game_env.module
    game_env.region.region_name = "<Harbour>"
    _play(game_env, 1)
    m.switch_slot("1")
    bar = game_env.elements["slot-bar"].innerHTML
    assert "&lt;Harbour&gt;" in bar and "round 2" in bar and "playing" in bar and "empty" in bar
