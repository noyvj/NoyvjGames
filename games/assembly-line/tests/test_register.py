"""register.json: every smoke request is understood by the engine, and a seeded fuzz of them never crashes and never writes a broken save."""

import json
import re
from pathlib import Path

import game
from shared_state import ROOT, fuzz_requests

GAME_DIR = Path(__file__).resolve().parent.parent
REG = json.loads((GAME_DIR / "register.json").read_text(encoding="utf-8"))


def call(request):
    return json.loads(game.handle(json.dumps(request)))


def test_every_smoke_action_is_one_the_engine_knows():
    call({"action": "reset"})
    for request in REG["smoke_actions"]:
        assert "error" not in call(request), request
    assert REG["working_title"]


def test_the_tags_are_ones_the_hub_already_has():
    hub = (ROOT / "index.html").read_text(encoding="utf-8")
    known = {tag for tags in re.findall(r'data-tags="([^"]*)"', hub) for tag in tags.split()}
    assert set(REG["tags"]) <= known


def test_fuzzing_the_smoke_actions_never_breaks_the_state():
    for seed in range(8):
        call({"action": "reset"})
        result = fuzz_requests(call, game.get_state, lambda rng, last: dict(rng.choice(REG["smoke_actions"])), seed, REG["smoke_steps"], check_every=1)
        assert not result["errors"], (seed, result["errors"][:3])
