"""register.json: every smoke request is understood by the engine, and a random walk over them never crashes or writes a save that will not load."""

import json
import random
from pathlib import Path

import game

REG = json.loads((Path(__file__).resolve().parent.parent / "register.json").read_text(encoding="utf-8"))


def call(request):
    return json.loads(game.handle(json.dumps(request)))


def test_every_smoke_action_is_one_the_engine_knows():
    call({"action": "reset", "level": "normal"})
    for request in REG["smoke_actions"]:
        assert "error" not in call(request), request
    assert REG["session"] == "short" and REG["tags"] == ["quick"]


def test_a_random_walk_never_breaks_the_save():
    rng = random.Random(5)
    for _ in range(4):
        call({"action": "reset", "level": "normal"})
        for _step in range(REG["smoke_steps"]):
            assert "error" not in call(rng.choice(REG["smoke_actions"]))
        state = json.loads(json.dumps(game.get_state()))
        game.load_state(state)
        assert json.loads(json.dumps(game.get_state())) == state
    call({"action": "open", "level": "normal"})
