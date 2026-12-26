"""QA-2: bugs found by feeding Lexis damaged saves."""
import importlib
import json

import pytest


@pytest.fixture
def game():
    module = importlib.import_module("game")
    module.handle(json.dumps({"action": "reset"}))
    yield module
    module.handle(json.dumps({"action": "reset"}))


def call(game, action, **extra):
    return json.loads(game.handle(json.dumps(dict(action=action, **extra))))


def test_damaged_stars_and_lamp_counts_never_stop_a_load(game):
    for stars in ([[1]], [{}], [None, 5, "nope", "s2"], "s1", 7):
        game.load_state({"discovered_stars": stars, "station": {"lamps": float("inf"), "door": "open"}, "scenes_seen": 1})
    assert game.get_state()["discovered_stars"] == ["s2"]
    assert call(game, "open")["station"] == {"lamps": 0, "door": "shut"}


def test_a_load_only_adds_tuned_stars_and_reset_forgets_them(game):
    call(game, "tune_star", id="s3")
    game.load_state({"discovered_stars": ["s1"]})
    assert game.get_state()["discovered_stars"] == ["s1", "s3"]
    game.load_state({})
    assert game.get_state()["discovered_stars"] == ["s1", "s3"]
    call(game, "reset")
    assert "discovered_stars" not in game.get_state()


def test_every_sign_on_the_museum_wall_has_a_drawing(game):
    view = call(game, "open")
    letters = [item["form"] for item in view["museum"] if item["planet"] in ("compound", "bridge")]
    assert letters and all(view["sign_paths"].get(letter) for letter in letters)
