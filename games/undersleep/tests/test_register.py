"""register.json: every smoke request is understood by the engine, and a random walk over them never crashes or writes a save that will not load."""

import json
import random
from pathlib import Path

import game

REG = json.loads((Path(__file__).resolve().parent.parent / "register.json").read_text(encoding="utf-8"))


def call(request):
    return json.loads(game.handle(json.dumps(request)))


def test_every_smoke_action_is_one_the_engine_knows():
    call({"action": "reset"})
    for request in REG["smoke_actions"]:
        assert "error" not in call(request), request


def test_every_engine_action_is_smoke_tested():
    assert set(game.ACTIONS) == {r["action"] for r in REG["smoke_actions"]}


def test_a_random_walk_never_breaks_the_save():
    rng = random.Random(11)
    for _ in range(12):
        call({"action": "reset"})
        if rng.random() < 0.5:
            call({"action": "story_begin", "anchor": rng.choice(["homebody", "planner", "owl"])})
        for _step in range(REG["smoke_steps"]):
            request = dict(rng.choice(REG["smoke_actions"]), level=rng.choice(["easy", "normal", "hard"]))
            if request["action"] == "reset":
                continue
            assert "error" not in call(request)
        state = json.loads(json.dumps(game.get_state()))
        game.load_state(state)
        assert json.loads(json.dumps(game.get_state())) == state


def test_garbage_saves_and_requests_are_harmless():
    for junk in (None, [], "x", {"runs": 3, "story": [], "wallet": "a", "owned": [1], "seen": None, "mode": "zzz"},
                 {"runs": {"days:nobody": {}, "days:you": {"body": {"energy": "a"}, "plan": [["x", 1, 2]], "pending": 5, "follow": [[1]]}}}):
        game.load_state(junk)
        assert "error" not in call({"action": "run"})
    for junk in ("{", "[]", json.dumps({"action": ["run"]}), json.dumps({"action": "nope"})):
        assert "error" in json.loads(game.handle(junk))
    for request in ({"action": "add", "kind": []}, {"action": "move", "i": "0"}, {"action": "touch", "field": "look", "value": {}},
                    {"action": "set_character", "id": {}}, {"action": "buy", "id": []}, {"action": "choose", "i": 9}):
        call({"action": "reset"})
        assert "error" not in call(request), request
