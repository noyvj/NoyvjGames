"""The fact cards and their sources: every card is placed in the story, names a real listed page, and that page is in sources.json and on About."""

import json
from pathlib import Path

from cards import CARDS, TOPICS
from info import view as about
from sources_read import DATE_READ, SOURCES
from story import STORIES, THREADS

GAME_DIR = Path(__file__).resolve().parent.parent


def test_there_are_36_cards_and_each_is_met_somewhere():
    assert len(CARDS) == 36
    placed = {s["card"] for t in THREADS for s in STORIES[t]["scenes"].values() if s["card"]}
    assert placed == set(CARDS)


def test_every_card_names_a_listed_source_and_every_source_is_used():
    assert {source for _t, source, _x in CARDS.values()} == set(SOURCES)
    assert all(topic in TOPICS for topic, _s, _x in CARDS.values())


def test_sources_json_and_the_about_page_list_the_same_pages():
    data = json.loads((GAME_DIR / "sources.json").read_text(encoding="utf-8"))
    assert data["game"] == "three-sides-of-the-story"
    urls = sorted(u for _t, _p, u in SOURCES.values())
    assert sorted(r["url"] for r in data["research"]) == urls and all(u.startswith("https://") for u in urls)
    assert all(r["read"] == DATE_READ for r in data["research"])
    assert sorted(s["url"] for s in about()["sources"]) == urls
    assert any(o["title"] == "Generated sound (Web Audio)" for o in data["other"])
    assert all(i["kind"] in ("book", "film", "game", "other", "show") for i in data["inspiration"])
