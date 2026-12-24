"""R4-CAPC: the Python behind the Desktop tools (hover card, trays, menu, seed tray)."""
import copy
import json


def test_card_and_menu_describe_a_plot_without_changing_it(game_env):
    m = game_env.module
    game_env.tick(5)
    before = copy.deepcopy(m.get_state())
    card = json.loads(m.desk_plot_card_json(0))
    assert card["label"] == "A1" and card["gain"].startswith("+")
    assert json.loads(m.desk_menu_json(0))["clear"] is True
    assert json.loads(m.desk_plot_card_json(99)) is None
    assert m.get_state() == before


def test_card_gain_is_what_the_next_tick_adds(game_env):
    m = game_env.module
    game_env.tick(3)
    plot = m.plots[0]
    gain, value = m.desk_next_gain(plot), plot.value
    game_env.tick(1)
    assert abs(plot.value - value - gain) < 1e-9


def test_seed_tray_moves_a_seedling_without_counting_a_new_replant(game_env):
    m = game_env.module
    game_env.tick(5)
    for index in (0, 1):
        game_env.select(index)
        game_env.clear()
    game_env.select(0)
    game_env.replant()
    game_env.tick(2)
    left, replants = m.plots[0].replant_ticks_remaining, m.total_replants
    assert "Stored" in m.desk_store_seed(0)
    assert m.plots[0].state == "bare" and len(m.seed_tray) == 1
    assert "Planted" in m.desk_plant_seed(0, 1)
    assert m.plots[1].state == "replanting" and m.plots[1].replant_ticks_remaining <= left
    assert m.seed_tray == [] and m.total_replants == replants


def test_seed_tray_refusals(game_env):
    m = game_env.module
    assert "replanting" in m.desk_store_seed(0)
    assert "empty" in m.desk_plant_seed(0, 0)
    assert m.seed_tray == []


def test_seed_tray_is_saved_only_when_used_and_old_saves_load_empty(game_env):
    m = game_env.module
    old = copy.deepcopy(m.get_state())
    assert "seed_tray" not in old
    game_env.select(0)
    game_env.clear()
    game_env.replant()
    m.desk_store_seed(0)
    saved = copy.deepcopy(m.get_state())
    assert len(saved["seed_tray"]) == 1
    game_env.reset_session()
    assert m.seed_tray == []
    m.load_state(saved)
    assert m.seed_tray == saved["seed_tray"]
    m.load_state(old)
    assert m.seed_tray == []
    m.load_state(dict(old, seed_tray=[{"ticks": "x"}, 4, {"ticks": 3, "species": "nonsense"}]))
    assert m.seed_tray == [{"species": None, "ticks": 3}]


def test_contract_tray_and_season_frames_and_minimap(game_env):
    m = game_env.module
    tray = json.loads(m.desk_contract_tray_json())
    assert tray["closed"] is False and tray["rows"]
    assert json.loads(m.desk_season_frames_json()) == []
    game_env.tick(40)
    assert len(json.loads(m.desk_season_frames_json())) == 1
    mini = json.loads(m.desk_minimap_json())
    assert len(mini["cells"]) == len(m.plots)
