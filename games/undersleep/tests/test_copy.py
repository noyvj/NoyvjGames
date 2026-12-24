"""Every string the game ships is checked for words it must not use: nothing medical, and never a journal or tracker."""

import json
import re
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
BANNED = r"\b(diagnos\w*|disorders?|treat|treats|treated|treatment\w*|cure[sd]?|insomnia|therap\w*|symptom\w*|medical|clinic\w*|patient|" \
         r"healthy|journal\w*|tracker\w*|life tracker|log your sleep|sleep log)\b"


def shipped():
    for pattern in ("*.py", "*.js", "*.html", "*.json"):
        for path in GAME_DIR.glob(pattern):
            if path.name != "pc.html":
                yield path


def test_no_banned_words_anywhere_the_player_might_read():
    found = []
    for path in shipped():
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for match in re.finditer(BANNED, line, re.I):
                found.append("%s:%d %s" % (path.name, number, match.group(0)))
    assert not found, found


def test_nothing_is_random_or_timed_in_the_engine():
    for path in GAME_DIR.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"^\s*(import|from) (random|time|datetime)\b", text, re.M), path.name


def test_achievement_file_is_valid_json():
    assert json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]
