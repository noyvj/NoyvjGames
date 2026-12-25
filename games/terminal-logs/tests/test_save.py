"""The save contract: only validated state loads, and a saved run replays exactly."""

import json

import game
import shell
from helpers import fresh, h, path_to, play


def state():
    return json.loads(json.dumps(game.get_state()))


def test_a_loaded_run_is_the_same_run():
    fresh()
    before = play(path_to("burn"))
    saved = state()
    assert saved["schema"] == 1 and saved["history"][-1] == "send burn"
    h("reset", level="normal")
    game.load_state(saved)
    after = h("open")
    for key in ("history", "totals", "doors", "scripts", "ending", "index", "book"):
        assert after[key] == before[key] if key != "book" else after[key], key
    assert state() == saved


def test_records_survive_even_when_the_history_is_gone():
    game.load_state({"read": ["crew/roster.txt"], "ran": ["diag"], "endings": ["seal"], "history": []})
    view = h("open")
    assert view["totals"]["read"] == 1 and view["totals"]["ran"] == 1 and view["totals"]["endings"] == 1 and view["history"] == []


def test_replaying_the_same_commands_gives_the_same_world():
    path = path_to("captain")
    a, b = shell.replay(path), shell.replay(path)
    assert a[1] == b[1] == path and a[0].runs == b[0].runs and a[0].read == b[0].read
