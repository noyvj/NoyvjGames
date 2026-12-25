"""R4-PC-22: the drone's scan log."""
import json


def test_scans_fill_the_log_and_the_map(game_env):
    m = game_env.module
    assert m.drone_scan() == 0 and m.drone_scan() == 1 and m.drone_scan(1) == 1 and m.drone_scan(999) == -1
    state = json.loads(m.drone_json())
    assert state["scans"] == 3 and state["mapped"] == [0, 1] and state["log"][0].startswith("B1: standing forest")
    for _ in range(40):
        m.drone_scan()
    state = json.loads(m.drone_json())
    assert len(state["mapped"]) == state["total"] and len(state["log"]) == m.DRONE_LOG_LIMIT
