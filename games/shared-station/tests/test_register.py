"""register.json: every smoke request is understood by the engine, and a random walk over them never crashes or writes a save that will not load."""

import json
import random
from pathlib import Path

import game

REG = json.loads((Path(__file__).resolve().parent.parent / "register.json").read_text(encoding="utf-8"))


def call(request):
    return json.loads(game.handle(json.dumps(request)))


def test_every_smoke_action_is_one_the_engine_knows():
    game.game = game.Station()
    for request in REG["smoke_actions"]:
        assert "error" not in call(request), request
    assert REG["session"] == "short" and REG["tags"] == ["quick"] and REG["working_title"] is True


def test_a_random_walk_never_breaks_the_save_or_darkens_a_room():
    rng = random.Random(5)
    for _ in range(4):
        game.game = game.Station()
        lit = set()
        for _step in range(REG["smoke_steps"]):
            request = rng.choice(REG["smoke_actions"])
            assert "error" not in call(request)
            if request["action"] == "reset":
                lit = set()
            assert lit <= game.game.progress.lit
            lit = set(game.game.progress.lit)
        state = json.loads(json.dumps(game.get_state()))
        game.game = game.Station()
        game.load_state(state)
        assert json.loads(json.dumps(game.get_state())) == state
