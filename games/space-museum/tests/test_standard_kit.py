"""The standard kit files: sources, What's New and the About page."""

import json
from pathlib import Path

import info
from helpers import fresh

GAME_DIR = Path(__file__).resolve().parent.parent


def load(name):
    return json.loads((GAME_DIR / name).read_text(encoding="utf-8"))


def test_sources_name_the_generated_sound_and_make_no_claims():
    sources = load("sources.json")
    assert sources["game"] == "space-museum" and sources["research"] == []
    assert any(s["title"] == "Generated sound (Web Audio)" for s in sources["other"])
    for item in sources["inspiration"]:
        assert item["kind"] in ("book", "film", "game", "other", "show")


def test_changelog_has_dated_entries():
    for entry in load("changelog.json")["changelog"]:
        assert len(entry["date"]) == 10 and entry["entry"]


def test_no_page_promises_silence_and_the_about_page_is_sent_with_the_view():
    page = (GAME_DIR / "index.html").read_text(encoding="utf-8") + json.dumps(info.INFO)
    assert "no sound" not in page.replace("No sound unless you switch it on.", "").lower()
    assert fresh()["info"]["pledge"]
