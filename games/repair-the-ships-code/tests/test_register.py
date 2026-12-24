"""register.json: every smoke request is understood by the engine, and a seeded fuzz of them never crashes and never writes a broken save."""

import importlib.util
import json
from pathlib import Path

import game

GAME_DIR = Path(__file__).resolve().parent.parent
REG = json.loads((GAME_DIR / "register.json").read_text(encoding="utf-8"))
_spec = importlib.util.spec_from_file_location("ship_code_smoke_support", GAME_DIR.parent.parent / "shared" / "tests" / "smoke_support.py")
support = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(support)


def call(request):
    return json.loads(game.handle(json.dumps(request)))


def test_every_smoke_action_is_one_the_engine_knows():
    call({"action": "restart"})
    for request in REG["smoke_actions"]:
        assert "error" not in call(request), request
    assert REG["session"] in ("short", "medium", "long") and REG["tags"] == ["quick"]


def test_fuzzing_the_smoke_actions_never_breaks_the_state():
    for seed in range(5):
        call({"action": "restart"})
        result = support.fuzz_requests(call, game.get_state, lambda rng, last: dict(rng.choice(REG["smoke_actions"])), seed, REG["smoke_steps"],
                                       check_every=1)
        assert not result["errors"], (seed, result["errors"][:3])
