"""The About page, its sources and the dates."""

import datetime
import json
import re
from pathlib import Path

import info

GAME_DIR = Path(__file__).resolve().parent.parent
SOURCES = json.loads((GAME_DIR / "sources.json").read_text(encoding="utf-8"))


def test_every_fact_has_a_source_in_sources_json_with_the_date_it_was_read():
    datetime.date.fromisoformat(info.DATE_READ)
    by_url = {s["url"]: s for s in SOURCES["research"]}
    assert len(info.FACTS) == len(SOURCES["research"])
    for fact in info.FACTS:
        source = by_url[fact["source"]["url"]]
        assert source["title"] == fact["source"]["title"] and source["by"] == fact["source"]["publisher"] and source["read"] == info.DATE_READ
        assert fact["source"]["url"].startswith("https://en.wikipedia.org/")


def test_sources_json_follows_the_shared_shape():
    assert SOURCES["game"] == "robot-repair-shop"
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", SOURCES["updated"])
    for s in SOURCES["research"]:
        datetime.date.fromisoformat(s["read"])


def test_the_view_has_the_framing_pledge_and_how():
    v = info.view()
    assert "invented" in v["framing"] and v["how"] and v["pledge"] and v["facts"] and v["date_read"] == info.DATE_READ
    assert "timer" in " ".join(v["pledge"]).lower()
