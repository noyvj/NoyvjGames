"""The About page and sources.json: the game is fiction, so the page names its inspiration only, says the rules are its own, and the bundled sources list matches."""

import json
import re
from pathlib import Path

import game
import info

GAME_DIR = Path(__file__).resolve().parent.parent
SOURCES = json.loads((GAME_DIR / "sources.json").read_text(encoding="utf-8"))
APP = "\n".join(p.read_text(encoding="utf-8") for p in sorted(GAME_DIR.glob("app*.js")))
HTML = (GAME_DIR / "index.html").read_text(encoding="utf-8")


def test_the_page_says_plainly_that_the_game_is_fiction_and_a_simplification():
    text = info.FRAMING.lower()
    assert "not a simulation" in text and "invented" in text and "simplification" in text and "rules" in text and "own" in text
    assert info.view()["facts"] == []                                   # no real-world fact is claimed, so none needs a source date


def test_the_inspiration_is_named_and_each_entry_is_in_sources_json_with_the_same_title():
    titles = [i["title"] for i in info.INSPIRATION]
    assert titles == ["Sokoban", "Ice-sliding puzzles"]
    assert [i["title"] for i in SOURCES["inspiration"]] == titles
    for src, page in zip(SOURCES["inspiration"], info.INSPIRATION):
        assert src["kind"] == page["kind"] and src["note"].startswith(page["note"][:40])


def test_sources_json_is_well_formed_and_credits_pyodide():
    assert SOURCES["game"] == "zero-g-shift" and re.fullmatch(r"\d{4}-\d{2}-\d{2}", SOURCES["updated"]) and SOURCES["research"] == []
    assert any(o["title"] == "Pyodide" and o["url"].startswith("https://") for o in SOURCES["other"])
    for group in ("inspiration", "other"):
        for e in SOURCES[group]:
            assert e["note"].strip() and e["title"].strip()
    assert {e["kind"] for e in SOURCES["inspiration"]} <= {"game", "show", "book", "film", "other"}


def test_the_view_carries_the_about_page_and_the_page_draws_it():
    v = game.game.view()
    assert v["info"] == info.view() and v["info"]["pledge"] and v["info"]["how"]
    for needle in ("info.inspiration", "info-page-sources", "Named as inspiration only", "info.how", "info.pledge"):
        assert needle in APP
    for needle in ('id="info-page-panel"', 'id="info-page-toggle-button"', 'id="info-page-sources"', "About Zero-G Shift"):
        assert needle in HTML


def test_the_pledge_is_true():
    text = " ".join(info.PLEDGE).lower()
    for claim in ("no timer", "nothing is lost", "no randomness", "free", "no sound"):
        assert claim in text
    assert len(info.HOW) >= 4 and all(len(line) > 40 for line in info.HOW)
