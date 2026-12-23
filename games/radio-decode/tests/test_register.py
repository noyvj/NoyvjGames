"""register.json: every smoke request is understood by the engine, and a seeded fuzz of them never crashes and never writes a broken save."""

import json
from pathlib import Path

import game
from shared_state import fuzz_requests

GAME_DIR = Path(__file__).resolve().parent.parent
REG = json.loads((GAME_DIR / "register.json").read_text(encoding="utf-8"))


def call(request):
    return json.loads(game.handle(json.dumps(request)))


def test_every_smoke_action_is_one_the_engine_knows():
    call({"action": "reset"})
    for request in REG["smoke_actions"]:
        assert "error" not in call(request), request
    assert REG["session"] in ("short", "medium", "long") and REG["tags"] == ["quick"]


def test_fuzzing_the_smoke_actions_never_breaks_the_state():
    for seed in range(8):
        call({"action": "reset"})
        result = fuzz_requests(call, game.get_state, lambda rng, last: dict(rng.choice(REG["smoke_actions"])), seed, REG["smoke_steps"], check_every=1)
        assert not result["errors"], (seed, result["errors"][:3])


def test_a_scripted_line_through_the_smoke_actions_files_the_first_message():
    call({"action": "reset"})
    call({"action": "jump", "id": "n01"})
    call({"action": "decoder", "slot": 1, "name": "bits"})
    for request in REG["smoke_actions"]:
        if request["action"] == "read" and request["letter"]:
            call(request)
    assert call({"action": "file"})["verdict"]["kind"] == "filed"
