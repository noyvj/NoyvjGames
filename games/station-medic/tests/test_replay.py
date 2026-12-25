"""FY-D4: Station Medic's replay, through the shared format (shared/replay.py)."""

import json
import re
from pathlib import Path

import pytest

import game
import progress
import replay as shared_replay
import sm_replay

GAME_DIR = Path(__file__).resolve().parent.parent


def send(**request):
    return json.loads(game.handle(json.dumps(request)))


@pytest.fixture(autouse=True)
def fresh():
    send(action="reset")
    send(action="difficulty", level="normal")
    yield
    send(action="reset")


def play(sid):
    """Finish a shift with the hint ladder and return its replay record."""
    send(action="pick", shift=sid)
    while not game.game.case.done(game.game.st):
        send(action="hint")
        send(action="hint")
        send(action="hint")
        assert send(action="hint_do")["ok"]
    run = json.loads(game.run_record())
    inputs = []
    for token in run["tokens"]:
        parts = token.split(":")
        item = {"action": parts[0]}
        item.update(zip(sm_replay.SCHEMA["args"][parts[0]], map(int, parts[1:])))
        inputs.append(item)
    return {"v": 1, "game": "station-medic", "seed": run["shift"], "mode": run["mode"], "inputs": inputs,
            "result": {"won": True, "score": run["grade"], "stats": [run["cost"]]}}


def replay(record):
    return json.loads(game.replay_run(json.dumps(record)))


def test_the_page_schema_matches_the_engine_schema():
    page = (GAME_DIR / "replay-panel.js").read_text(encoding="utf-8")
    assert json.loads(re.search(r"var SCHEMA = (\{.*\});", page).group(1)) == sm_replay.SCHEMA


@pytest.mark.parametrize("sid", [c["shifts"][-1] for c in progress.CHAPTERS])
def test_a_played_shift_round_trips_through_a_code_to_the_same_end(sid):
    record = play(sid)
    code = shared_replay.encode(record, sm_replay.SCHEMA)
    assert code.startswith("REPLAY-STATIONMEDIC-")
    out = replay(shared_replay.decode(code, sm_replay.SCHEMA)["record"])
    assert out["ok"] and out["rejected"] == 0 and len(out["frames"]) == len(record["inputs"]) + 1
    end = out["frames"][-1]["view"]
    assert end["done"] and end["seal"] == "Clean" and all(p["settled"] for p in end["patients"])
    assert not out["frames"][0]["view"]["done"]


def test_a_replay_never_changes_the_game_or_the_save():
    record = play("2-1")
    send(action="pick", shift="1-2")
    send(action="borrow", item=0)
    before = (game.get_state(), game.run_record(), send(action="open"))
    assert replay(record)["ok"]
    assert (game.get_state(), game.run_record(), send(action="open")) == before


def test_junk_and_stale_moves_are_refused_without_raising():
    record = play("1-1")
    assert replay(dict(record, seed="9-9"))["error"] == "seed"
    assert replay(dict(record, game="signal"))["ok"] is False
    for text in ("", "not json", "[]", "x" * 40000):
        assert json.loads(game.replay_run(text))["ok"] is False
    stale = replay(dict(record, inputs=[{"action": "treat", "p": 99, "x": 99}, {"action": "borrow", "item": 50}] + record["inputs"]))
    assert stale["ok"] and stale["rejected"] == 2 and stale["frames"][-1]["view"]["done"]


def test_the_record_follows_undo_and_restore():
    send(action="borrow", item=0)
    send(action="borrow", item=0)
    send(action="undo")
    assert json.loads(game.run_record())["tokens"] == ["borrow:0"]
    send(action="restore")
    assert json.loads(game.run_record())["tokens"] == []
