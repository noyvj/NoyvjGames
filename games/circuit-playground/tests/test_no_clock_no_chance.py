"""Standing rules, checked in the source: the engine reads no clock and no random source, and the game ships no audio files."""

import re
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent


def test_no_clock_and_no_randomness_in_the_engine():
    for path in GAME_DIR.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"^\s*(import|from)\s+(random|time|datetime|secrets|uuid)\b", text, re.M), path.name
    for path in GAME_DIR.glob("*.js"):
        text = path.read_text(encoding="utf-8")
        assert "Math.random" not in text and "Date.now" not in text and "setInterval" not in text, path.name


def test_no_audio_files():
    assert not [p.name for p in GAME_DIR.rglob("*") if p.suffix.lower() in (".mp3", ".wav", ".ogg", ".m4a")]
