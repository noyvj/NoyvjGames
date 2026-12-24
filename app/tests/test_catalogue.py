"""The social features' game list stays in step with the site's."""

import json
from pathlib import Path

import pytest

import catalogue

MANIFEST = Path(__file__).resolve().parents[2] / "game-manifest.json"


@pytest.mark.skipif(not MANIFEST.is_file(), reason="only app/ is checked out")
def test_every_game_with_achievements_is_listed():
    missing = sorted(set(json.loads(MANIFEST.read_text())["achievements"]) - set(catalogue.GAMES))
    assert not missing, f"add these to app/catalogue.py: {missing}"
