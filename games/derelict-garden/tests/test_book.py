"""The Greenhouse Book and what the game says about real plants."""

import json
from pathlib import Path

import plants
import plants_real
from helpers import fresh, h, place_all, restore_all

GAME_DIR = Path(__file__).resolve().parent.parent


def cards(view):
    return {c["id"]: c for shelf in view["book"] for c in shelf["cards"]}


def test_a_card_fills_when_its_plant_first_blooms_and_stays_filled():
    fresh()
    view = h("book")
    assert len(cards(view)) == 60 and not any(c["found"] for c in cards(view).values())
    assert [s["total"] for s in view["book"]] == [12, 8, 10, 10, 20]
    mint = cards(view)["mint"]
    assert "fact" not in mint and mint["hint_name"] == "Mint" and mint["needs"] == ["Water"]
    place_all("s1")
    h("clear")
    mint = cards(h("book"))["mint"]
    assert mint["found"] and mint["latin"] == "Mentha spicata" and mint["art"].startswith("<svg") and "Lamiaceae" in mint["fact"]


def test_every_card_fills():
    fresh()
    restore_all()
    view = h("book")
    assert all(c["found"] for c in cards(view).values()) and view["totals"]["cards"] == 60


def test_real_cards_are_sourced_and_made_up_ones_say_so():
    for p in plants.ALL:
        if p["real"]:
            assert p["fact"].startswith("GBIF places ") and isinstance(p["gbif"], int) and p["family"].endswith("ae")
        else:
            assert p["gbif"] is None and "Made up" in p["fact"] and not p["nasa"]
    assert set(plants_real.NASA_NOTES) <= set(plants.BY_ID) and all(n.startswith("NASA says") for n in plants_real.NASA_NOTES.values())
    sources = json.loads((GAME_DIR / "sources.json").read_text(encoding="utf-8"))
    urls = [r["url"] for r in sources["research"]]
    assert plants_real.NASA_URL in urls and any("gbif.org" in u for u in urls)
    assert all(r["read"] == plants_real.DATE_READ for r in sources["research"])


def test_the_about_page_says_the_needs_are_not_gardening_advice():
    info = fresh()["info"]
    assert "not gardening advice" in info["framing"] and len(info["facts"]) == 2
    assert all(f["source"]["url"].startswith("https://") and f["source"]["date_read"] for f in info["facts"])
