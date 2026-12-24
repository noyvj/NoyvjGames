"""R4-DRPC: the Python behind the Desktop tools: what they read, and the per-round record the timeline uses."""
import copy
import json


def test_desk_json_reads_every_round_and_changes_nothing(game_env):
    m = game_env.module
    for _ in range(3):
        game_env.invest("housing")
        game_env.advance_round()
    before = copy.deepcopy(m.get_state())
    data = json.loads(m.desk_json())
    assert [row["round"] for row in data["rows"]] == [1, 2, 3]
    assert data["rows"][-1]["capacity"] == m.region.total_capacity()
    assert data["rows"][-1]["level"] in ("stable", "strained", "critical")
    assert data["now"]["round"] == 4 and data["neighbor"] is None
    assert m.get_state() == before


def test_town_log_is_saved_only_once_used_and_old_saves_load(game_env):
    m = game_env.module
    assert "town_log" not in m.get_state()
    game_env.advance_round()
    saved = copy.deepcopy(m.get_state())
    assert len(saved["town_log"]) == 1
    assert m.load_state(saved) is not False and m.region.town_log == saved["town_log"]
    old = {key: value for key, value in saved.items() if key != "town_log"}
    m.load_state(old)
    assert m.region.town_log == []
    assert all(row["capacity"] is None for row in json.loads(m.desk_json())["rows"])
    m.load_state(dict(saved, town_log=[[1], "x", [0, 1, 1, 1, 1, 1, 1], [2, 1, 2, "a", 0, 0, 0]]))
    assert m.region.town_log == []
